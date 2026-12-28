# Corpus-wide organic discovery of parallel / diverging passage pairs.
# No story or event lists: candidates come from nearest neighbours in the context-aware semantic space,
# are re-scored with the same resonance blend as build.py, and are labelled only by the generic detectors in organic.py.
# Inputs: work/v2/prep.pkl, svd.npy, tfidf.npz, organic.npz, stem_df.pkl, proper.pkl, aliases.json
# Outputs: work/v2/discover.json, table organic_pairs in sacred_graph.db
import pickle,json,sys,time,sqlite3,numpy as np,scipy.sparse as sp
from collections import Counter,defaultdict
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
W=ROOT+'/'; t0=time.time()
exec(open(W+'pipeline/organic.py').read()); exec(open(W+'pipeline/aliaslib.py').read())
d=pickle.load(open(W+'work/v2/prep.pkl','rb')); P,tags,alias=d['P'],d['tags'],d['alias']; N=len(P)
qadj=np.load(W+'work/v2/organic.npz')['qadj'].astype(np.float32); SDF=pickle.load(open(W+'work/v2/stem_df.pkl','rb')); PROPER=pickle.load(open(W+'work/v2/proper.pkl','rb'))
AL,amatch=load_aliases(W+'data/aliases.json')
Z=np.load(W+'work/v2/svd.npy').astype(np.float32); X=sp.load_npz(W+'work/v2/tfidf.npz').tocsr()
bk=np.array([hash(p['book']) for p in P]); _sp=np.r_[False,bk[1:]==bk[:-1]]; _sn=np.r_[bk[:-1]==bk[1:],False]
Zp=np.zeros_like(Z); Zp[1:]=Z[:-1]; Zp[~_sp]=0; Zn=np.zeros_like(Z); Zn[:-1]=Z[1:]; Zn[~_sn]=0
ZC=Z+0.5*(Zp+Zn); ZC/=np.linalg.norm(ZC,axis=1,keepdims=True)+1e-12; del Zp,Zn
Sp_=sp.csr_matrix((_sp[1:].astype(np.float32),(np.arange(1,N),np.arange(0,N-1))),shape=(N,N)); Sn_=sp.csr_matrix((_sn[:-1].astype(np.float32),(np.arange(0,N-1),np.arange(1,N))),shape=(N,N))
XC=(X+0.5*(Sp_@X+Sn_@X)).tocsr(); XC=(sp.diags(1/(np.sqrt(np.asarray(XC.multiply(XC).sum(1)).ravel())+1e-9))@XC).tocsr()
def ctxtext(i): return ' '.join(P[j]['text'] for j in (i-1,i,i+1) if 0<=j<N and bk[j]==bk[i])
def figs(i): return {s:g for g,ss in amatch(P[i]['text'],P[i]['religion']).items() if g.startswith('FIG_') for s in ss}
coll=np.array([hash(p['collection']) for p in P]); rel=np.array([hash(p['religion']) for p in P])
L=np.array([len(p['text']) for p in P])
C=np.where((qadj>=0.55)&(L>=60)&(L<=700))[0]; print('candidates',len(C),round(time.time()-t0,1),'s',flush=True)
import os
CACHE=W+'work/v2/discover_nn.npy'
if os.path.exists(CACHE): pairs=np.load(CACHE)
else:
    ZCc=ZC[C]; KC,KR=4,3; acc=[]
    for s0 in range(0,len(C),1024):
        rows=C[s0:s0+1024]; S=ZCc[s0:s0+1024]@ZCc.T
        S[coll[rows][:,None]==coll[C][None,:]]=-1
        for K,mask in ((KC,None),(KR,rel[rows][:,None]==rel[C][None,:])):
            if mask is not None: S[mask]=-1
            top=np.argpartition(-S,K,axis=1)[:,:K]; v=np.take_along_axis(S,top,1); ok=v>0.3
            ii=np.repeat(rows,K).reshape(-1,K)[ok]; jj=C[top][ok]; acc.append(np.stack([np.minimum(ii,jj),np.maximum(ii,jj)],1))
    pairs=np.unique(np.concatenate(acc),axis=0); np.save(CACHE,pairs)
a,b=pairs[:,0],pairs[:,1]; print('neighbour pairs',len(pairs),round(time.time()-t0,1),'s',flush=True)
sem=0.3*(Z[a]*Z[b]).sum(1)+0.7*(ZC[a]*ZC[b]).sum(1)
lex=np.asarray(XC[a].multiply(XC[b]).sum(1)).ravel(); raw=np.asarray(X[a].multiply(X[b]).sum(1)).ravel()
tg=[set(dict(h)) for h in tags]; jac=np.array([len(tg[i]&tg[j])/max(1,len(tg[i]|tg[j])) for i,j in pairs])
ali=np.array([min(len(set(alias[i])&set(alias[j])),2)/2 for i,j in pairs])
res=0.45*sem+0.25*lex+0.12*jac+0.08*ali+0.10*(qadj[a]+qadj[b])/2
keep=np.where(raw<0.85)[0]; keep=keep[np.argsort(-res[keep])][:60000]
print('scoring done; detector pass on',len(keep),round(time.time()-t0,1),'s',flush=True)
out=[]
for k in keep:
    i,j=int(a[k]),int(b[k]); r=float(res[k]); ti,tj=P[i]['text'],P[j]['text']
    if dup(ti,tj): continue
    code,det=0,''
    if r>=0.4:
        ok,cue=stance(ti,tj,SDF,N)
        if ok: code,det=2,cue
    if code==0 and r>=0.5 and lex[k]>=0.15:
        ok,dd=differing(ctxtext(i),ctxtext(j),figs(i),figs(j))
        if ok and (dd.startswith('names') or lex[k]>=0.3): code,det=1,dd
    out.append((r,i,j,code,det,float(sem[k]),float(lex[k])))
print('detector pass',Counter(o[3] for o in out),round(time.time()-t0,1),'s',flush=True)
# diverse selection by calculated score only, spread fairly over tradition-family pairs:
# each (family, family) pair is a bucket; buckets take turns (best remaining score first), so one large family
# (e.g. Abrahamic, the biggest share of the corpus) cannot fill the list. Caps: 2 per collection pair, 3 per book,
# FP_CAP per family pair, REL_CAP endpoints per religion.
r99=float(np.percentile([o[0] for o in out],99.5))
QUOTA={1:int(sys.argv[1]) if len(sys.argv)>1 else 70,2:int(sys.argv[2]) if len(sys.argv)>2 else 40,0:int(sys.argv[3]) if len(sys.argv)>3 else 20}
FP_CAP=int(sys.argv[4]) if len(sys.argv)>4 else 12; REL_CAP=int(sys.argv[5]) if len(sys.argv)>5 else 22
fam=lambda i:P[i]['tradition_family']
def fkey(o): return tuple(sorted((fam(o[1]),fam(o[2]))))
def skey(o): return o[0]+0.5*o[6] if o[3]==1 else o[0]
sel=[]; cp=Counter(); bu=Counter(); got=Counter(); fpc=Counter(); rc=Counter()
def admissible(o):
    i,j=o[1],o[2]; key=tuple(sorted((P[i]['collection'],P[j]['collection'])))
    if cp[key]>=2 or bu[P[i]['book']]>=3 or bu[P[j]['book']]>=3 or fpc[fkey(o)]>=FP_CAP: return False
    if rc[P[i]['religion']]>=REL_CAP or rc[P[j]['religion']]>=REL_CAP: return False
    if o[3]==0 and P[i]['religion']==P[j]['religion']: return False
    return True
def take(o):
    i,j=o[1],o[2]; sel.append(o); cp[tuple(sorted((P[i]['collection'],P[j]['collection'])))]+=1; bu[P[i]['book']]+=1; bu[P[j]['book']]+=1
    fpc[fkey(o)]+=1; rc[P[i]['religion']]+=1; rc[P[j]['religion']]+=1; got[o[3]]+=1
for code in (2,1,0):
    B=defaultdict(list)
    for o in out:
        if o[3]==code: B[fkey(o)].append(o)
    for k in B: B[k].sort(key=lambda o:-skey(o))
    pos={k:0 for k in B}
    while got[code]<QUOTA[code]:
        moved=False
        for k in sorted(B,key=lambda k:-(skey(B[k][pos[k]]) if pos[k]<len(B[k]) else -9)):
            if got[code]>=QUOTA[code]: break
            while pos[k]<len(B[k]):
                o=B[k][pos[k]]; pos[k]+=1
                if admissible(o): take(o); moved=True; break
        if not moved: break
sel.sort(key=lambda o:(-(o[3]>0),-o[0]))
D=[dict(a=o[1],b=o[2],res=round(o[0],4),score=min(99,round(100*o[0]/r99)),flag=o[3],detail=o[4],cross=P[o[1]]['religion']!=P[o[2]]['religion']) for o in sel]
LABEL={0:'Shared motif',1:'Parallel account · differing details',2:'Contrasting stance'}
json.dump(dict(pairs=D,stats=dict(family_pairs={'↔'.join(k):v for k,v in fpc.items()},candidates=int(len(C)),neighbour_pairs=int(len(pairs)),scored=len(out),flags={LABEL[k]:v for k,v in Counter(o[3] for o in out).items()},selected={LABEL[k]:v for k,v in got.items()}),r99=r99),open(W+'work/v2/discover.json','w'))
db=sqlite3.connect(W+'sacred_graph.db'); cu=db.cursor(); cu.execute('DROP TABLE IF EXISTS organic_pairs')
cu.execute('CREATE TABLE organic_pairs(passage_a TEXT, passage_b TEXT, resonance REAL, semantic REAL, lexical REAL, flag_code INT, flag_label TEXT, flag_detail TEXT, featured INT)')
fs={(o[1],o[2]) for o in sel}
cu.executemany('INSERT INTO organic_pairs VALUES(?,?,?,?,?,?,?,?,?)',[(P[o[1]]['passage_id'],P[o[2]]['passage_id'],round(o[0],4),round(o[5],4),round(o[6],4),o[3],LABEL[o[3]],o[4],int((o[1],o[2]) in fs)) for o in out if o[3] or (o[1],o[2]) in fs])
db.commit(); print('selected',got,'db rows',cu.execute('select count(*) from organic_pairs').fetchone()[0],round(time.time()-t0,1),'s')
for o in sel[:40]: print(LABEL[o[3]][:9],round(o[0],3),P[o[1]]['book'][:28],P[o[1]]['chapter'],P[o[1]]['verse'],'~',P[o[2]]['book'][:28],P[o[2]]['chapter'],P[o[2]]['verse'],'|',o[4][:90])
