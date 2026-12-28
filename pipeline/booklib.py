# shared helpers (exec'd by build.py / simtune.py / validate.py). Expects P,tags,qual,Z,CONCEPTS,SALIENCE in scope.
FAM_ORDER=['Abrahamic','Esoteric, Gnostic & Mystery','Iranian','Dharmic','East Asian','Ancient & Indigenous','Strange & Fringe']
nodes=defaultdict(list)
for i,p in enumerate(P): nodes[p['node']].append(i)
rel_fam={p['religion']:p['tradition_family'] for p in P}
religions=sorted(rel_fam,key=lambda r:(FAM_ORDER.index(rel_fam[r]),r))
books=[]
for nid,idx in nodes.items():
    p0=P[idx[0]]; colls=Counter(P[i]['collection'] for i in idx)
    books.append(dict(id=nid,label=p0['node_label'],religion=p0['religion'],family=p0['tradition_family'],collection=colls.most_common(1)[0][0],collections=list(colls),n=len(idx),words=sum(P[i]['words'] for i in idx),idx=idx))
books.sort(key=lambda b:(religions.index(b['religion']),b['idx'][0]))
B=len(books); C=len(CONCEPTS)
book_of=np.zeros(len(P),dtype=np.int32)
for bi,b in enumerate(books): book_of[b['idx']]=bi
cnt=np.zeros((B,C)); pcount=np.zeros((B,C))
for i,h in enumerate(tags):
    bi=book_of[i]
    for ci,n in h: cnt[bi,ci]+=min(n,3); pcount[bi,ci]+=1
words=np.array([b['words'] for b in books],float); npass=np.array([b['n'] for b in books],float)
per1k=cnt/words[:,None]*1000; dens100=pcount/npass[:,None]*100
df=(pcount>=2).sum(0); idf=np.log((B+1)/(df+1))+1
SAL=np.array([SALIENCE.get(c[0],1.0) for c in CONCEPTS])
V=np.log1p(per1k)*idf*SAL
Zc=np.clip((V-V.mean(0))/(V.std(0)+1e-9),-2.5,3.0)
def _cos(M): Mn=M/(np.linalg.norm(M,axis=1,keepdims=True)+1e-12); return Mn@Mn.T
def book_sims():
    CS=_cos(Zc)
    q=np.array(qual,dtype=np.float32)
    M=np.zeros((B,Z.shape[1]),np.float32)
    for bi,b in enumerate(books):
        w=q[b['idx']]+0.05; M[bi]=(Z[b['idx']]*w[:,None]).sum(0)/w.sum()
    Mc=M-M.mean(0); SS=_cos(Mc)
    return CS,SS,M
def v1sim():
    X1=np.sqrt(per1k)*(np.log((B+1)/((per1k>0.05).sum(0)+1))+1); return _cos(X1)
