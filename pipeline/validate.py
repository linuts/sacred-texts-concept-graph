# Before/after benchmark + divergence ("same topic, different stance") validation suite. Output: work/v2/validation.json + stdout
import json,re,pickle,sqlite3,numpy as np,scipy.sparse as sp,random
from collections import defaultdict,Counter
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
W=ROOT+'/'
exec(open(W+'pipeline/concepts.py').read()); exec(open(W+'pipeline/organic.py').read()); exec(open(W+'pipeline/aliaslib.py').read())
d=pickle.load(open(W+'work/v2/prep.pkl','rb')); P,tags,qual,alias=d['P'],d['tags'],d['qual'],d['alias']
Z=np.load(W+'work/v2/svd.npy'); X=sp.load_npz(W+'work/v2/tfidf.npz').tocsr(); qual=np.array(qual)
import os
QADJ=os.environ.get('QADJ','1')=='1'; LEXCTX=float(os.environ.get('LEXCTX','0.5'))
if QADJ: qual=np.load(W+'work/v2/organic.npz')['qadj']
SDF=pickle.load(open(W+'work/v2/stem_df.pkl','rb')); PROPER=pickle.load(open(W+'work/v2/proper.pkl','rb')); _,amatch=load_aliases(W+'data/aliases.json')
def figs(i): return {s:g for g,ss in amatch(P[i]['text'],P[i]['religion']).items() if g.startswith('FIG_') for s in ss}
exec(open(W+'pipeline/booklib.py').read())
AIDS=sorted({g for a in alias for g in a}); AI={g:i for i,g in enumerate(AIDS)}
pid={p['passage_id']:i for i,p in enumerate(P)}
tagset=[set(c for c,_ in h) for h in tags]
import os
CTXW=0.7
bkey=np.array([hash(p['book']) for p in P]); same_prev=np.r_[False,bkey[1:]==bkey[:-1]]; same_next=np.r_[bkey[:-1]==bkey[1:],False]
Zp=np.zeros_like(Z); Zp[1:]=Z[:-1]; Zp[~same_prev]=0; Zn=np.zeros_like(Z); Zn[:-1]=Z[1:]; Zn[~same_next]=0
ZC=Z+0.5*(Zp+Zn); ZC/=np.linalg.norm(ZC,axis=1,keepdims=True)+1e-12
_bk=np.array([hash(p['book']) for p in P]); _sp=np.r_[False,_bk[1:]==_bk[:-1]]; _sn=np.r_[_bk[:-1]==_bk[1:],False]
_D=sp.diags; _n=len(P)
Sh_prev=sp.csr_matrix((_sp[1:].astype(np.float32),(np.arange(1,_n),np.arange(0,_n-1))),shape=(_n,_n))
Sh_next=sp.csr_matrix((_sn[:-1].astype(np.float32),(np.arange(0,_n-1),np.arange(1,_n))),shape=(_n,_n))
XC=(X+LEXCTX*(Sh_prev@X+Sh_next@X)).tocsr(); _nr=np.sqrt(np.asarray(XC.multiply(XC).sum(1)).ravel())+1e-9; XC=sp.diags(1/_nr)@XC; XC=XC.tocsr()
def ctxtext(i): return ' '.join(P[j]['text'] for j in (i-1,i,i+1) if 0<=j<len(P) and bkey[j]==bkey[i])
def res(i,J):
    J=np.asarray(J); sem=(1-CTXW)*(Z[J]@Z[i])+CTXW*(ZC[J]@ZC[i]); lex=(XC[J]@XC[i].T).toarray().ravel() if LEXCTX>0 else (X[J]@X[i].T).toarray().ravel()
    jac=np.array([len(tagset[i]&tagset[j])/max(1,len(tagset[i]|tagset[j])) for j in J])
    ali=np.array([min(len(set(alias[i])&set(alias[j])),2)/2 for j in J])
    return 0.45*sem+0.25*lex+0.12*jac+0.08*ali+0.10*(qual[J]+qual[i])/2, sem
OUT={}
# ---------------- A. score spread
v1=json.load(open(W+'work/v1/ui_v1.json')); v2=json.load(open(W+'work/ui.json'))
s1=np.array([e[2] for e in v1['E']]); s2=np.array([e[2] for e in v2['E']])
pc=lambda s:[round(float(x),3) for x in np.percentile(s,[5,25,50,75,95])]
OUT['spread']=dict(v1=dict(n=len(s1),pct=pc(s1),iqr=round(float(np.subtract(*np.percentile(s1,[75,25]))),3)),v2=dict(n=len(s2),pct=pc(s2),iqr=round(float(np.subtract(*np.percentile(s2,[75,25]))),3)))
print('SPREAD',OUT['spread'])
# ---------------- B. false positives: polysemous terms v1 vs v2 tags
v1c=open(W+'work/v1/concepts_v1.py').read(); ns={}; exec(v1c,ns); C1={c[0]:re.compile(c[3],re.I) for c in ns['CONCEPTS']}
C2={c[0]:re.compile(c[3],re.I) for c in CONCEPTS}
probe={'the_way':r'\bthe way\b','light':r'\blights?\b','karma':r'\b(?:works|deeds?)\b','grace':r'\bblessed\b','soul':r'\bspirits?\b','wisdom':r'\b(?:understanding|wise)\b','obedience':r'\b(?:muslims?|submit\w*)\b','self_control':r'\bsenses\b','hell':r'\b(?:the fire|the pit)\b','revelation':r'\b(?:the book|tablets?|inspired)\b'}
v2id={'fire':'sacred_fire'}
random.seed(4); samp=random.sample(range(len(P)),40000); fp={}
for c,rx in probe.items():
    r1=C1[c]; r2=C2[v2id.get(c,c)]; amb=re.compile(rx,re.I)
    only=[i for i in samp if r1.search(P[i]['text']) and len(r1.findall(P[i]['text']))==len(amb.findall(P[i]['text']))]
    kept=[i for i in only if r2.search(P[i]['text'])]
    n1=sum(1 for i in samp if r1.search(P[i]['text'])); n2=sum(1 for i in samp if r2.search(P[i]['text']))
    ex=[P[i]['text'][:120] for i in only if i not in kept][:1]
    fp[c]=dict(v1_tags=n1,v2_tags=n2,v1_tags_only_via_ambiguous=len(only),still_tagged_in_v2=len(kept),dropped_example=ex)
OUT['false_positives']=fp
for c,v in fp.items(): print('FP',c,v['v1_tags'],'->',v['v2_tags'],'| ambiguous-only',v['v1_tags_only_via_ambiguous'],'kept',v['still_tagged_in_v2'])
# ---------------- C. pair resonance before vs after
db1=sqlite3.connect(W+'work/v1/sacred_graph_v1.db')
tp1={(b,c):json.loads(t)[0] for b,c,t in db1.execute('select book_node,concept_id,top_passage_ids from book_concepts') if json.loads(t)}
bk1=[r[0] for r in db1.execute('select book_node from books order by rowid')]; cc1=[r[0] for r in db1.execute('select concept_id from concepts order by rowid')]
r1=[];s1_=[]
for e in v1['E']:
    for c in e[3][:2]:
        a=tp1.get((bk1[e[0]],cc1[c])); b=tp1.get((bk1[e[1]],cc1[c]))
        if a and b and a in pid and b in pid:
            r,s=res(pid[a],[pid[b]]); r1.append(float(r[0])); s1_.append(float(s[0]))
pairs=json.load(open(W+'work/v2/pairs.json'))
r2=[];s2_=[]
for e in pairs['pairs']:
    for x in e['pairs']:
        r,s=res(x['a'],[x['b']]); r2.append(float(r[0])); s2_.append(float(s[0]))
OUT['pair_quality']=dict(v1=dict(n=len(r1),mean_resonance=round(np.mean(r1),3),mean_semantic_cos=round(np.mean(s1_),3),share_sem_ge_0_5=round(float(np.mean(np.array(s1_)>=0.5)),3)),v2=dict(n=len(r2),mean_resonance=round(np.mean(r2),3),mean_semantic_cos=round(np.mean(s2_),3),share_sem_ge_0_5=round(float(np.mean(np.array(s2_)>=0.5)),3)))
reuse1=Counter(); 
for e in v1['E']:
    for c in e[3][:2]:
        for bb in (e[0],e[1]): reuse1[tp1.get((bk1[bb],cc1[c]))]+=1
reuse2=Counter(x[k] for e in pairs['pairs'] for x in e['pairs'] for k in ('a','b'))
OUT['pair_quality']['v1']['max_reuse_of_one_passage']=max(reuse1.values()); OUT['pair_quality']['v2']['max_reuse_of_one_passage']=max(reuse2.values())
print('PAIRS',OUT['pair_quality'])
# ---------------- D. divergence suite
def gold(bi,rx,extra=None,chap=None):
    r=re.compile(rx,re.I) if rx else None; e=re.compile(extra,re.I) if extra else None
    return [i for i in books[bi]['idx'] if (r is None or r.search(P[i]['text'])) and (e is None or e.search(P[i]['text'])) and (chap is None or chap(P[i]['chapter'],P[i]['verse']))]
def anchor(bi,sub): return next(i for i in books[bi]['idx'] if sub in P[i]['text'])
V=lambda lo,hi,ch:(lambda c,v:c==ch and v.isdigit() and lo<=int(v)<=hi)
FLOODB=r'\b(?:ship|aboard|rain|storm|deluge|flood|dove|swallow|raven|nisir|waters|tempest|whirlwind)\b'
CASES=[
 ('Great Flood','Genesis',8,'And the waters prevailed, and were increased','Epic of Gilgamesh',208,FLOODB,None,lambda c,v:c=='11',(202,302)),
 ('Great Flood','Genesis',8,'And the waters prevailed, and were increased','Quran 10–16 (Surah Hud)',84,None,None,V(25,49,'11'),(202,302)),
 ('Great Flood','Quran 10–16 (Surah Hud)',84,'Swallow thy water','Epic of Gilgamesh',208,FLOODB,None,lambda c,v:c=='11',(202,302)),
 ('Crucifixion','Matthew',47,'And they crucified him, and parted','Quran 3–4',81,None,None,V(155,159,'4'),(101,)),
 ('Crucifixion','John',50,'Where they crucified him','Quran 3–4',81,None,None,V(155,159,'4'),(101,)),
 ('Nature of the self','Katha Upanishad',156,'The knowing (Self) is not born','Dhammapada',134,None,None,V(277,279,'20'),(102,)),
 ('Nature of the self','Bhagavad Gita',144,'indestructible, eternal, unborn','Questions of King Milinda',143,r'\b(?:permanent|soul|ego|individuality)\b',None,None,(102,)),
 ('Creation','Genesis',8,'And God said, Let there be light: and there was light.','Enuma Elish',206,r'\btiamat\b',r'\b(?:split|half|cut|carcass|fashion\w*|heaven|creat\w+|body)\b',None,(105,)),
 ('Creation','Genesis',8,'And God said, Let there be light: and there was light.','Prose Edda: Gylfaginning',211,r'\b(?:ymer|ymir|ginungagap|ginnungagap|audhumbla|bur|borr)\b',None,None,(105,)),
 ('Creation','Genesis',8,'In the beginning God created','Tao Te Ching',192,None,None,lambda c,v:c in ('1','25','42','51','40'),(106,)),
 ('Violence vs non-violence','Bhagavad Gita',144,'Slain, you will obtain heaven','Acaranga Sutra',172,r'\b(?:injur\w*|kill\w*|hurt\w*|harm\w*)\b',r'\b(?:beings|living|creatures|life)\b',None,(103,)),
 ('Violence vs non-violence','Joshua',13,'And they utterly destroyed all that was in the city','Matthew',47,None,None,lambda c,v:c=='5' and v.isdigit() and 38<=int(v)<=48,(103,)),
]
TOMB=[('Matthew',47,'He is not here: for he is risen'),('Mark',48,'Be not affrighted'),('Luke',49,'seek ye the living'),('John',50,'taken away the Lord'),('Gospel of Peter (in Gospels of Nicodemus, Peter & Mary)',76,'we saw an angel of God roll'),('Urantia Book IV',226,'the five women, laden with their ointm')]
rows=[]
def evalcase(topic,na,a,asub,nb,b,rb,rb2,chap,want):
    GB=set(gold(b,rb,rb2,chap))
    try: ia=anchor(a,asub)
    except StopIteration: return dict(topic=topic,a=na,b=nb,error='anchor not found')
    if not GB: return dict(topic=topic,a=na,b=nb,error='no gold passages')
    Jb=np.array(books[b]['idx']); r,_=res(ia,Jb); order=Jb[np.argsort(-r)]
    rank=next(k+1 for k,j in enumerate(order) if j in GB); best_gold=next(int(j) for j in order if j in GB)
    st=stance(P[ia]['text'],P[best_gold]['text'],SDF,len(P))
    df_=differing(ctxtext(ia),ctxtext(best_gold),figs(ia),figs(best_gold)) if not dup(P[ia]['text'],P[best_gold]['text']) else (False,'')
    flag='Contrasting stance' if st[0] else 'Parallel account · differing details' if df_[0] else 'Shared motif'; det=st[1] if st[0] else df_[1]
    return dict(topic=topic,a=na,b=nb,gold_b=len(GB),b_size=len(Jb),rank_of_first_gold=rank,hit_at_5=rank<=5,
                a_ref=f"{P[ia]['book']} {P[ia]['chapter']}:{P[ia]['verse']}",a_text=P[ia]['text'][:260],
                b_ref=f"{P[best_gold]['book']} {P[best_gold]['chapter']}:{P[best_gold]['verse']}",b_text=P[best_gold]['text'][:260],
                flag=flag,detail=det)
for c in CASES:
    r=evalcase(*c); rows.append(r)
    print('\nCASE',r['topic'],'|',r['a'],'<->',r['b'],'| rank',r.get('rank_of_first_gold'),'of',r.get('b_size'),'| flag:',r.get('flag'),r.get('error',''))
    if 'a_text' in r: print('  A',r['a_ref'],':',r['a_text'][:170]); print('  B',r['b_ref'],':',r['b_text'][:170])
TR=r'\b(?:sepulchre|sepulcher|tomb)\b'; TR2=r'\b(?:risen|rolled|roll|not here|empty|linen|taken away|angel|young man|two men)\b'
tomb=[]
for x in range(len(TOMB)):
    for y in range(len(TOMB)):
        if x==y: continue
        (na,a,sa),(nb,b,_)=TOMB[x],TOMB[y]
        r=evalcase('Empty tomb',na,a,sa,nb,b,TR,TR2,None,(201,301)); tomb.append(r)
for r in tomb:
    print('TOMB',r['a'],'->',r['b'],'rank',r.get('rank_of_first_gold'),'of',r.get('b_size'),'|',r.get('flag'),'|',(r.get('detail') or '')[:150],r.get('error',''))
OUT['divergence_suite']=rows; OUT['empty_tomb']=tomb
ok=[r for r in rows+tomb if 'rank_of_first_gold' in r]
OUT['suite_summary']=dict(cases=len(ok),hit_at_1=sum(r['rank_of_first_gold']==1 for r in ok),hit_at_5=sum(r['hit_at_5'] for r in ok),median_rank=float(np.median([r['rank_of_first_gold'] for r in ok])),stance_flags=sum(r['flag']=='Contrasting stance' for r in ok),differing_flags=sum(r['flag'].startswith('Parallel') for r in ok),hit_at_10=sum(r['rank_of_first_gold']<=10 for r in ok),mrr=round(float(np.mean([1/r['rank_of_first_gold'] for r in ok])),3))
print('\nSUITE',OUT['suite_summary'])
json.dump(OUT,open(W+'work/v2/validation'+os.environ.get('VTAG','')+'.json','w'),indent=1,ensure_ascii=False,default=str)
