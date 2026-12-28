# Sacred Texts Concept Graph — build v2
# Inputs: work/v2/prep.pkl (prep.py), work/v2/tfidf.npz + svd.npy (semantic.py), concepts.py, aliases.json, organic.py (+ organic_prep.py outputs: organic.npz, stem_df.pkl, proper.pkl)
# Outputs: passages.csv, sacred_graph.db, sacred_graph.graphml, sacred_graph.json, work/ui.json (base), work/v2/pairs.json, work/v2/book_sim.npy
import json,re,html,csv,sqlite3,os,math,pickle,time,sys
from collections import defaultdict,Counter
import numpy as np,scipy.sparse as sp
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
W=ROOT+'/'; t0=time.time()
exec(open(W+'pipeline/concepts.py').read()); exec(open(W+'pipeline/organic.py').read()); exec(open(W+'pipeline/aliaslib.py').read())
d=pickle.load(open(W+'work/v2/prep.pkl','rb')); P,tags,qual,alias=d['P'],d['tags'],d['qual'],d['alias']
Z=np.load(W+'work/v2/svd.npy'); X=sp.load_npz(W+'work/v2/tfidf.npz').tocsr()
exec(open(W+'pipeline/booklib.py').read())
AL,amatch=load_aliases(W+'data/aliases.json'); AIDS=list(AL); AI={g:i for i,g in enumerate(AIDS)}
# boilerplate-adjusted quality: formulaic shingles shared by >=6 books (greetings, doxologies) are down-weighted
qual=np.load(W+'work/v2/organic.npz')['qadj'].astype(np.float32); SDF=pickle.load(open(W+'work/v2/stem_df.pkl','rb')); PROPER=pickle.load(open(W+'work/v2/proper.pkl','rb'))
LABEL={1:'Parallel account · differing details',2:'Contrasting stance'}
tagd=[dict(h) for h in tags]
# context-aware passage vectors: each verse blended with its neighbours in the same book (tuned on the validation suite: CTXW=0.7)
CTXW=0.7
bkey=np.array([hash(p['book']) for p in P]); _sp=np.r_[False,bkey[1:]==bkey[:-1]]; _sn=np.r_[bkey[:-1]==bkey[1:],False]
Zp=np.zeros_like(Z); Zp[1:]=Z[:-1]; Zp[~_sp]=0; Zn=np.zeros_like(Z); Zn[:-1]=Z[1:]; Zn[~_sn]=0
ZC=Z+0.5*(Zp+Zn); ZC/=np.linalg.norm(ZC,axis=1,keepdims=True)+1e-12; del Zp,Zn
_n=len(P)
_Sp=sp.csr_matrix((_sp[1:].astype(np.float32),(np.arange(1,_n),np.arange(0,_n-1))),shape=(_n,_n)); _Sn=sp.csr_matrix((_sn[:-1].astype(np.float32),(np.arange(0,_n-1),np.arange(1,_n))),shape=(_n,_n))
XC=(X+0.5*(_Sp@X+_Sn@X)).tocsr(); XC=(sp.diags(1/(np.sqrt(np.asarray(XC.multiply(XC).sum(1)).ravel())+1e-9))@XC).tocsr(); del _Sp,_Sn
def figs(i): return {s:g for g,ss in amatch(P[i]['text'],P[i]['religion']).items() if g.startswith('FIG_') for s in ss}
def organic_flag(i,j,r):
    # story-agnostic detectors; no event lists. 2 = negation asymmetry around a shared rare word, 1 = shared anchor with diverging names/numbers
    ti,tj=P[i]['text'],P[j]['text']
    if dup(ti,tj): return 0,''
    if r>=0.4:
        ok,cue=stance(ti,tj,SDF,len(P))
        if ok: return 2,cue
    if r>=0.5 and XC[i].multiply(XC[j]).sum()>=0.15:
        ok,det=differing(ctxtext(i),ctxtext(j),figs(i),figs(j))
        if ok: return 1,det
    return 0,''
def ctxtext(i): return ' '.join(P[j]['text'] for j in (i-1,i,i+1) if 0<=j<len(P) and bkey[j]==bkey[i])
print('books',B,'concepts',C,round(time.time()-t0,1),'s')
# ================= Stage 2: book similarity =================
CS,SS,_=book_sims()
Bm=sp.csr_matrix((np.ones(len(P)),(book_of,np.arange(len(P)))),shape=(B,len(P)))
T=(Bm@X).toarray(); dfb=(T>0).sum(0); T2=np.log1p(T)*np.log((B+1)/(dfb+1))
T2n=T2/(np.linalg.norm(T2,axis=1,keepdims=True)+1e-12); BS=T2n@T2n.T
iu=np.triu_indices(B,1)
def zs(S): v=S[iu]; return (S-v.mean())/v.std()
WC,WB,WL=0.35,0.45,0.20
ZS=WC*zs(CS)+WB*zs(BS)+WL*zs(SS); np.fill_diagonal(ZS,ZS[iu].max())
v=ZS[iu]; zmed,z999=np.median(v),np.percentile(v,99.9)
DISP=np.clip((ZS-zmed)/(z999-zmed),0,1)**0.6*0.97; np.fill_diagonal(DISP,1)
np.save(W+'work/v2/book_sim.npy',ZS); np.save(W+'work/v2/book_disp.npy',DISP)
# ---- edges: per book 3 same-tradition + 5 cross-tradition nearest
pairs={}
for bi in range(B):
    order=np.argsort(-ZS[bi])
    same=[j for j in order if j!=bi and books[j]['religion']==books[bi]['religion']][:3]
    cross=[j for j in order if j!=bi and books[j]['religion']!=books[bi]['religion']][:5]
    for j in same+cross: a,c=min(bi,j),max(bi,j); pairs[(a,c)]=float(DISP[a,c])
strong={(a,c):float(DISP[a,c]) for a,c in zip(*iu) if DISP[a,c]>=0.7}
allpairs=dict(strong); allpairs.update(pairs)
ev=np.array(list(pairs.values())); print('edges',len(pairs),'display score p5/25/50/75/95',np.percentile(ev,[5,25,50,75,95]).round(3))
# ---- characteristic & shared concepts
ok=pcount>=2
def top_concepts(bi,k=10):
    s=np.maximum(Zc[bi],0)*SAL*ok[bi]+1e-3*V[bi]*ok[bi]
    return [int(c) for c in np.argsort(-s)[:k] if s[c]>0]
for bi,b in enumerate(books): b['top']=top_concepts(bi)
def shared(a,c,k=8):
    m=ok[a]&ok[c]
    s=(np.sqrt(np.maximum(Zc[a],0.05)*np.maximum(Zc[c],0.05))*SAL+0.08*np.minimum(V[a],V[c]))*m
    return [int(ci) for ci in np.argsort(-s)[:k] if s[ci]>0]
# ================= Stage 3: passage-to-passage pairing =================
NC_=len(AIDS)
Cbin=sp.csr_matrix(([1.0]*sum(len(h) for h in tags),([i for i,h in enumerate(tags) for _ in h],[ci for h in tags for ci,_ in h])),shape=(len(P),C))
rows,cols=[],[]
for i,a in enumerate(alias):
    for g in a: rows.append(i); cols.append(AI[g])
Abin=sp.csr_matrix((np.ones(len(rows)),(rows,cols)),shape=(len(P),NC_))
ccount=np.asarray(Cbin.sum(1)).ravel()
_cand={}
def cand(bi,ci,k=50):
    key=(bi,ci)
    if key in _cand: return _cand[key]
    ids=[i for i in books[bi]['idx'] if ci in tagd[i]]
    sc=[qual[i]*(1+0.15*min(tagd[i][ci],3))+0.04*min(len(tagd[i]),5) for i in ids]
    o=np.argsort(sc)[::-1][:k]; r=np.array([ids[j] for j in o],dtype=np.int64)
    r=r[qual[r]>=0.3] if (qual[r]>=0.3).sum()>=3 else r
    _cand[key]=r; return r
def resonance(A,Bx,ci):
    sem=(1-CTXW)*(Z[A]@Z[Bx].T)+CTXW*(ZC[A]@ZC[Bx].T)
    lex=(XC[A]@XC[Bx].T).toarray()
    inter=(Cbin[A]@Cbin[Bx].T).toarray()-1
    un=ccount[A][:,None]+ccount[Bx][None,:]-1-inter
    jac=np.where(un>0,inter/np.maximum(un,1),0)
    ali=np.minimum((Abin[A]@Abin[Bx].T).toarray(),2)/2
    q=(qual[A][:,None]+qual[Bx][None,:])/2
    return 0.45*sem+0.25*lex+0.12*jac+0.08*ali+0.10*q, sem, lex, ali
ED=sorted(pairs.items(),key=lambda x:-x[1])
MATS=[]  # per edge: list of (ci, A, B, R)
for (a,c),s in ED:
    lst=[]
    for ci in shared(a,c,6):
        A=cand(a,ci); Bx=cand(c,ci)
        if len(A)==0 or len(Bx)==0: continue
        R,sem,lex,ali=resonance(A,Bx,ci); lst.append((ci,A,Bx,R))
    MATS.append(lst)
print('resonance matrices',sum(len(m) for m in MATS),round(time.time()-t0,1),'s')
NTH_X=int(sys.argv[2]) if len(sys.argv)>2 else 3; NTH_S=int(sys.argv[3]) if len(sys.argv)>3 else 2
def select(lam,record=False):
    pool=set(); out=[]
    for k,((a,c),s) in enumerate(ED):
        nth=NTH_X if books[a]['religion']!=books[c]['religion'] else NTH_S
        used=set(); chosen=[]
        for ci,A,Bx,R in MATS[k]:
            if len(chosen)>=nth: break
            pen=lam*(np.array([i not in pool for i in A],float)[:,None]+np.array([j not in pool for j in Bx],float)[None,:])
            mask=np.array([i in used for i in A])[:,None]|np.array([j in used for j in Bx])[None,:]
            S=R-pen; S[mask]=-9
            ia,ib=np.unravel_index(np.argmax(S),S.shape)
            if S[ia,ib]<-5 or R[ia,ib]<0.12: continue
            i,j=int(A[ia]),int(Bx[ib]); used|={i,j}; pool|={i,j}
            chosen.append((ci,i,j,float(R[ia,ib])))
        out.append(chosen)
    return pool,out
TARGET=int(sys.argv[1]) if len(sys.argv)>1 else 1750
lo,hi=0.0,2.0
for it in range(12):
    lam=(lo+hi)/2; pool,sel=select(lam)
    if len(pool)>TARGET: lo=lam
    else: hi=lam
lam=hi; pool,sel=select(lam); pool0,sel0=select(0.0)
mean_r=np.mean([x[3] for s in sel for x in s]); mean_r0=np.mean([x[3] for s in sel0 for x in s])
print('lambda %.3f pool %d (unconstrained pool %d); mean resonance %.3f vs unconstrained %.3f'%(lam,len(pool),len(pool0),mean_r,mean_r0))
allr=np.array([x[3] for s in sel for x in s]); r99=float(np.percentile(allr,99))
# ---- tags & alias crossovers per chosen pair
PAIRS=[]
codes=Counter()
for k,((a,c),s) in enumerate(ED):
    lst=[]
    for ci,i,j,r in sel[k]:
        code,det=organic_flag(i,j,r)
        codes[code]+=1
        sa=set(alias[i]); sb=set(alias[j]); sh=sorted(sa&sb,key=lambda g:-AL[g].get('weight',1))
        lst.append(dict(ci=int(ci),a=int(i),b=int(j),res=round(r,4),score=min(99,round(100*r/r99)),flag=code,detail=det,aliases=sh))
    PAIRS.append(dict(a=int(a),b=int(c),sim=float(s),pairs=lst))
print('pair flags',{LABEL.get(k,k):v for k,v in codes.items()})
# ---- inspector picks (reuse pool where possible)
use=Counter(x for s in sel for t in s for x in (t[1],t[2]))
def pick(bi,ci):
    best=[i for i in cand(bi,ci) if i in pool]
    if best: return max(best,key=lambda i:(use[i],qual[i]))
    cc=cand(bi,ci); return int(cc[0]) if len(cc) else None
XI={}
for bi,b in enumerate(books):
    for ci in b['top'][:4]:
        i=pick(bi,ci)
        if i is not None: XI[f'p{bi}.{ci}']=i
    mine=[i for i in pool if book_of[i]==bi]
    s0=max(mine,key=lambda i:(qual[i]*min(len(tagd[i]),4),use[i])) if mine else max(b['idx'],key=lambda i:qual[i]*min(len(tagd[i]),4))
    XI[f's{bi}.0']=int(s0)
for ci in range(C):
    order=sorted(range(B),key=lambda bi:-dens100[bi,ci]); seen=set(); n=0
    for bi in order:
        if dens100[bi,ci]<=0 or n>=6: break
        r=books[bi]['religion']
        if r in seen or not ok[bi,ci]: continue
        i=pick(bi,ci)
        if i is None: continue
        seen.add(r); n+=1; XI.setdefault(f'p{bi}.{ci}',i)
POOL=sorted(set(pool)|set(XI.values())); print('final pool',len(POOL),'XI',len(XI))
json.dump(dict(pool=[int(i) for i in POOL],xi={k:int(v) for k,v in XI.items()},pairs=PAIRS,lam=lam,r99=r99,weights=[WC,WB,WL]),open(W+'work/v2/pairs.json','w'),default=int)
# ================= outputs: CSV, DB, graph =================
cols=['passage_id','religion','tradition_family','collection','book','chapter','verse','text','source']
with open(W+'passages.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(cols+['quality'])
    for i,p in enumerate(P): w.writerow([p[c] for c in cols]+[float(qual[i])])
if os.path.exists(W+'sacred_graph.db'): os.remove(W+'sacred_graph.db')
db=sqlite3.connect(W+'sacred_graph.db'); cu=db.cursor()
cu.executescript('''
CREATE TABLE passages(passage_id TEXT PRIMARY KEY, religion TEXT, tradition_family TEXT, collection TEXT, book TEXT, chapter TEXT, verse TEXT, text TEXT, source TEXT, book_node TEXT, word_count INT, quality REAL);
CREATE VIRTUAL TABLE passages_fts USING fts5(passage_id UNINDEXED, religion, book, text, content='passages', content_rowid='rowid');
CREATE TABLE books(book_node TEXT PRIMARY KEY, label TEXT, religion TEXT, tradition_family TEXT, collection TEXT, collections TEXT, passage_count INT, word_count INT, x REAL, y REAL, z REAL);
CREATE TABLE concepts(concept_id TEXT PRIMARY KEY, name TEXT, theme TEXT, regex TEXT, salience REAL, passage_count INT, book_count INT, religion_count INT);
CREATE TABLE passage_concepts(passage_id TEXT, concept_id TEXT, match_count INT, PRIMARY KEY(passage_id,concept_id));
CREATE TABLE alias_groups(group_id TEXT PRIMARY KEY, label TEXT, category TEXT, weight REAL, aliases_json TEXT);
CREATE TABLE passage_aliases(passage_id TEXT, group_id TEXT, match_count INT, PRIMARY KEY(passage_id,group_id));
CREATE TABLE book_concepts(book_node TEXT, concept_id TEXT, passage_count INT, match_count INT, density_per_100_passages REAL, per_1000_words REAL, tfidf_weight REAL, zscore REAL, top_passage_ids TEXT, PRIMARY KEY(book_node,concept_id));
CREATE TABLE book_similarity(book_a TEXT, book_b TEXT, concept_cosine REAL, bookidf_cosine REAL, lsa_cosine REAL, blended_z REAL, display_score REAL, in_ui INT, PRIMARY KEY(book_a,book_b));
CREATE TABLE bridge_passage_pairs(book_a TEXT, book_b TEXT, concept_id TEXT, passage_a TEXT, passage_b TEXT, resonance REAL, match_score INT, flag_code INT, flag_label TEXT, flag_detail TEXT, shared_alias_groups TEXT);
CREATE TABLE nodes(node_id TEXT PRIMARY KEY, node_type TEXT, label TEXT, religion TEXT, tradition_family TEXT, theme TEXT, size REAL, x REAL, y REAL, z REAL, properties TEXT);
CREATE TABLE edges(edge_id INTEGER PRIMARY KEY, source TEXT, target TEXT, edge_type TEXT, weight REAL, cross_religion INT, shared_concepts TEXT, properties TEXT);
CREATE INDEX pc_c ON passage_concepts(concept_id); CREATE INDEX pa_g ON passage_aliases(group_id); CREATE INDEX e_s ON edges(source); CREATE INDEX e_t ON edges(target); CREATE INDEX p_b ON passages(book_node);
''')
cu.executemany('INSERT INTO passages VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',[(p['passage_id'],p['religion'],p['tradition_family'],p['collection'],p['book'],p['chapter'],p['verse'],p['text'],p['source'],p['node'],p['words'],float(qual[i])) for i,p in enumerate(P)])
cu.execute("INSERT INTO passages_fts(rowid,passage_id,religion,book,text) SELECT rowid,passage_id,religion,book,text FROM passages")
cu.executemany('INSERT INTO passage_concepts VALUES(?,?,?)',[(P[i]['passage_id'],CONCEPTS[ci][0],n) for i,h in enumerate(tags) for ci,n in h])
cu.executemany('INSERT INTO alias_groups VALUES(?,?,?,?,?)',[(g,a['label'],a['category'],a.get('weight',1.0),json.dumps(a['aliases'],ensure_ascii=False)) for g,a in AL.items()])
cu.executemany('INSERT INTO passage_aliases VALUES(?,?,?)',[(P[i]['passage_id'],g,n) for i,a in enumerate(alias) for g,n in a.items()])
for bi,b in enumerate(books):
    for ci in range(C):
        if pcount[bi,ci]==0: continue
        tp=[P[int(i)]['passage_id'] for i in cand(bi,ci,3)]
        cu.execute('INSERT INTO book_concepts VALUES(?,?,?,?,?,?,?,?,?)',(b['id'],CONCEPTS[ci][0],int(pcount[bi,ci]),int(cnt[bi,ci]),round(float(dens100[bi,ci]),3),round(float(per1k[bi,ci]),4),round(float(V[bi,ci]),4),round(float(Zc[bi,ci]),3),json.dumps(tp)))
for a,c in zip(*iu):
    if DISP[a,c]>=0.35 or (a,c) in pairs:
        cu.execute('INSERT INTO book_similarity VALUES(?,?,?,?,?,?,?,?)',(books[a]['id'],books[c]['id'],round(float(CS[a,c]),4),round(float(BS[a,c]),4),round(float(SS[a,c]),4),round(float(ZS[a,c]),3),round(float(DISP[a,c]),4),int((a,c) in pairs)))
for e in PAIRS:
    for x in e['pairs']:
        cu.execute('INSERT INTO bridge_passage_pairs VALUES(?,?,?,?,?,?,?,?,?,?,?)',(books[e['a']]['id'],books[e['b']]['id'],CONCEPTS[x['ci']][0],P[x['a']]['passage_id'],P[x['b']]['passage_id'],x['res'],x['score'],x['flag'],LABEL.get(x['flag'],''),x['detail'],json.dumps(x['aliases'])))
cstats=[]
for ci,c in enumerate(CONCEPTS):
    pc=int(pcount[:,ci].sum()); bc=int(ok[:,ci].sum()); rcn=len({books[bi]['religion'] for bi in range(B) if ok[bi,ci]})
    cstats.append((pc,bc,rcn)); cu.execute('INSERT INTO concepts VALUES(?,?,?,?,?,?,?,?)',(c[0],c[1],c[2],c[3],SALIENCE.get(c[0],1.0),pc,bc,rcn))
# religion overlap from blended book scores
R_=len(religions); rid=[religions.index(b['religion']) for b in books]
GN=[]; GE=[]
themes=[]
for c in CONCEPTS:
    if c[2] not in themes: themes.append(c[2])
for r in religions: GN.append(dict(node_id='religion:'+r,node_type='religion',label=r,religion=r,tradition_family=rel_fam[r],theme=None,size=float(sum(b['n'] for b in books if b['religion']==r)),pos=np.zeros(3)))
for bi,b in enumerate(books): GN.append(dict(node_id='book:'+b['id'],node_type='book',label=b['label'],religion=b['religion'],tradition_family=b['family'],theme=None,size=b['n'],pos=np.zeros(3),props=dict(collection=b['collection'],passages=b['n'],words=b['words'])))
for ci,c in enumerate(CONCEPTS): GN.append(dict(node_id='concept:'+c[0],node_type='concept',label=c[1],religion=None,tradition_family=None,theme=c[2],size=cstats[ci][0],pos=np.zeros(3),props=dict(passages=cstats[ci][0],books=cstats[ci][1],religions=cstats[ci][2])))
for t in themes: GN.append(dict(node_id='theme:'+t,node_type='theme',label=t,religion=None,tradition_family=None,theme=t,size=0,pos=np.zeros(3)))
for g,a in AL.items(): GN.append(dict(node_id='alias:'+g,node_type='alias_group',label=a['label'],religion=None,tradition_family=None,theme=a['category'],size=int(Abin[:,AI[g]].sum()),pos=np.zeros(3)))
for bi,b in enumerate(books): GE.append(('book:'+b['id'],'religion:'+b['religion'],'BELONGS_TO',1.0,0,None,None))
for ci,c in enumerate(CONCEPTS): GE.append(('concept:'+c[0],'theme:'+c[2],'IN_THEME',1.0,0,None,None))
for bi,b in enumerate(books):
    for ci in range(C):
        if ok[bi,ci]: GE.append(('book:'+b['id'],'concept:'+CONCEPTS[ci][0],'MENTIONS',round(float(dens100[bi,ci]),3),0,None,json.dumps(dict(passages=int(pcount[bi,ci]),per_1000_words=round(float(per1k[bi,ci]),4),distinctiveness_z=round(float(Zc[bi,ci]),3)))))
pmap={(e['a'],e['b']):e for e in PAIRS}
for (a,c),s in sorted(allpairs.items(),key=lambda x:-x[1]):
    sh=shared(a,c); cross=int(books[a]['religion']!=books[c]['religion']); e=pmap.get((a,c))
    pp=[dict(concept=CONCEPTS[x['ci']][0],passage_a=P[x['a']]['passage_id'],passage_b=P[x['b']]['passage_id'],resonance=x['res'],flag=LABEL.get(x['flag'],'')) for x in (e['pairs'] if e else [])]
    GE.append(('book:'+books[a]['id'],'book:'+books[c]['id'],'SHARES_CONCEPTS',round(s,4),cross,json.dumps([CONCEPTS[ci][0] for ci in sh]),json.dumps(dict(display_score=round(s,4),blended_z=round(float(ZS[a,c]),3),concept_cos=round(float(CS[a,c]),4),bookidf_cos=round(float(BS[a,c]),4),lsa_cos=round(float(SS[a,c]),4),in_ui=(a,c) in pairs,passage_pairs=pp))))
for a in range(R_):
    for c in range(a+1,R_):
        ia=[bi for bi in range(B) if rid[bi]==a]; ic=[bi for bi in range(B) if rid[bi]==c]
        s=float(DISP[np.ix_(ia,ic)].max())
        if s>=0.3: GE.append(('religion:'+religions[a],'religion:'+religions[c],'RELIGION_OVERLAP',round(s,4),1,None,json.dumps(dict(best_book_pair_score=round(s,4)))))
for i,a in enumerate(alias):
    pass
for n in GN: cu.execute('INSERT INTO nodes VALUES(?,?,?,?,?,?,?,?,?,?,?)',(n['node_id'],n['node_type'],n['label'],n['religion'],n['tradition_family'],n['theme'],float(n['size']),*map(float,n['pos']),json.dumps(n.get('props',{}))))
for k,e in enumerate(GE): cu.execute('INSERT INTO edges VALUES(?,?,?,?,?,?,?,?)',(k+1,*e))
for bi,b in enumerate(books): cu.execute('INSERT INTO books VALUES(?,?,?,?,?,?,?,?,?,?,?)',(b['id'],b['label'],b['religion'],b['family'],b['collection'],json.dumps(b['collections']),b['n'],b['words'],0.0,0.0,0.0))
db.commit()
pickle.dump(dict(GN=GN,GE=GE),open(W+'work/v2/graph.pkl','wb'))
# ================= base UI payload (layout.py adds L/CL, context.py adds pool contexts) =================
def r1(x):
    x=round(float(x),1); return int(x) if x==int(x) else x
UI=dict(D=[[r1(v) for v in dens100[bi]] for bi in range(B)],
  R=[[r,rel_fam[r],int(sum(b['n'] for b in books if b['religion']==r))] for r in religions],
  F=[f for f in FAM_ORDER if f in set(rel_fam.values())],
  C=[[c[1],themes.index(c[2]),cstats[ci][0],cstats[ci][1],cstats[ci][2],[0,0,0]] for ci,c in enumerate(CONCEPTS)],
  T=themes,
  B=[[b['label'],religions.index(b['religion']),b['collection'][:80],b['n'],[0,0,0],[[ci,r1(dens100[bi,ci])] for ci in b['top']]] for bi,b in enumerate(books)],
  E=[[e['a'],e['b'],round(e['sim'],3),shared(e['a'],e['b'])] for e in PAIRS])
json.dump(UI,open(W+'work/ui.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(dict(passages=len(P),religions=len(religions),books=B,concepts=C,themes=len(themes),alias_groups=len(AL),graph_nodes=len(GN),graph_edges=len(GE),edge_types=Counter(e[2] for e in GE),ui_edges=len(PAIRS),passage_pairs=sum(len(e['pairs']) for e in PAIRS)),open(W+'work/stats.json','w'),indent=1)
print('done',round(time.time()-t0,1),'s; graph nodes',len(GN),'edges',len(GE))
