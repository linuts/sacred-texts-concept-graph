# Stage 2: TF-IDF + truncated SVD (LSA) over all passages' normalized text (archaic English normalized,
# light stemming, + concept tokens c_* and alias tokens a_* from aliases.json). Output: work/v2/tfidf.npz, svd.npy
import pickle,time,numpy as np,scipy.sparse as sp,json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
W=ROOT+'/'; t0=time.time()
d=pickle.load(open(W+'work/v2/prep.pkl','rb')); norm=d['norm']
vec=TfidfVectorizer(token_pattern=r'(?u)\b[a-z_][a-z_]+\b',min_df=3,max_df=0.2,sublinear_tf=True,dtype=np.float32)
X=vec.fit_transform(norm); print('tfidf',X.shape,X.nnz,round(time.time()-t0,1),'s')
svd=TruncatedSVD(n_components=200,algorithm='randomized',n_iter=6,random_state=7)
Z=svd.fit_transform(X).astype(np.float32); print('svd explained %.3f'%svd.explained_variance_ratio_.sum(),round(time.time()-t0,1),'s')
Zn=normalize(Z)
sp.save_npz(W+'work/v2/tfidf.npz',X.tocsr()); np.save(W+'work/v2/svd.npy',Zn)
json.dump(vec.get_feature_names_out().tolist(),open(W+'work/v2/vocab.json','w'))
# quick sanity: nearest terms in LSA term space for a few probes
T=normalize(svd.components_.T); voc=vec.vocabulary_; inv={i:w for w,i in voc.items()}
for w in ['a_fig_jesus','a_realm_underworld','a_concept_cosmic_order','c_rebirth','ahimsa','nirvana','flood','tomb']:
    if w in voc:
        s=T@T[voc[w]]; print(w,'->',[inv[i] for i in np.argsort(-s)[1:9]])
