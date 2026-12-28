# Organic corpus statistics (no hand-picked stories):
#  * boilerplate score per passage = share of its word 4-grams that recur in >= BOOKS_MIN different books
#    (formulas such as epistle greetings or hadith isnads), used to down-weight formulaic passages
#  * document frequency of stems (for the stance detector's "shared content word" test)
import pickle,re,numpy as np,json,time
from collections import Counter
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
W=ROOT+'/'; t0=time.time()
d=pickle.load(open(W+'work/v2/prep.pkl','rb')); P,norm,qual=d['P'],d['norm'],np.array(d['qual'],np.float32)
BOOKS_MIN=6
bk={}; book_id=np.array([bk.setdefault(p['node'],len(bk)) for p in P],np.int64)
TOK=re.compile(r"[a-z]+")
hs=[];bs=[];own=[]
for i,p in enumerate(P):
    w=TOK.findall(p['text'].lower())
    sh={hash(' '.join(w[k:k+4])) for k in range(len(w)-3)}
    own.append(np.fromiter(sh,np.int64,len(sh)))
    hs.extend(sh); bs.extend([book_id[i]]*len(sh))
hs=np.array(hs,np.int64); bs=np.array(bs,np.int64)
pair=np.unique(np.stack([hs,bs],1),axis=0)
u,cnt=np.unique(pair[:,0],return_counts=True)
common=u[cnt>=BOOKS_MIN]
lens=np.array([len(o) for o in own]); allh=np.concatenate(own); pid=np.repeat(np.arange(len(own)),lens)
hit=np.isin(allh,u[cnt>=BOOKS_MIN]).astype(np.float32)
boiler=(np.bincount(pid,weights=hit,minlength=len(own))/np.maximum(lens,1)).astype(np.float32)
print('shingles',len(u),'formulaic shingles',len(common),round(time.time()-t0,1),'s')
qadj=qual*(1-0.8*np.clip((boiler-0.15)/0.6,0,1))
df=Counter()
for s in norm:
    df.update({t for t in s.split() if not t.startswith(('c_','a_'))})
np.savez(W+'work/v2/organic.npz',boiler=boiler,qadj=qadj)
pickle.dump(dict(df),open(W+'work/v2/stem_df.pkl','wb'))
# capitalisation statistics: a word counts as a proper name when it is (almost) never written in lower case
import unicodedata
def fold(w): return ''.join(c for c in unicodedata.normalize('NFKD',w) if not unicodedata.combining(c)).lower()
CW=re.compile(r"[^\W\d_][^\W_'’-]*(?:['’-][^\W\d_]+)*"); lc=Counter(); cap=Counter()
for p in P:
    for w in CW.findall(p['text']):
        if w[0].isupper(): cap[fold(w)]+=1
        else: lc[fold(w)]+=1
proper={w for w,c in cap.items() if c>=2 and lc.get(w,0)<=0.08*c}
pickle.dump(proper,open(W+'work/v2/proper.pkl','wb')); print('proper names',len(proper))
for q in ['Grace be unto you, and peace, from God our Father','Paul, and Silvanus','IGNATIUS who is also called Theophorus','Narrated Abu Huraira']:
    ix=[i for i,p in enumerate(P) if p['text'].startswith(q)][:3]
    print(q[:30],[(P[i]['book'][:25],round(float(boiler[i]),2),round(float(qual[i]),2),round(float(qadj[i]),2)) for i in ix])
print('share of passages with boiler>0.5',round(float((boiler>0.5).mean()),3),'done',round(time.time()-t0,1))
