# Layout v2: 3D positions from the blended book similarity (build.py -> work/v2/book_disp.npy).
# Similarity layout = classical MDS + stress refinement on distance (1 - display score); tradition-cluster layout as before.
# Writes positions to sacred_graph.db (books/nodes + book_layout_similarity), work/ui.json (B pos, C pos, L, CL),
# and exports sacred_graph.graphml + sacred_graph.json.
import sqlite3,json,math,pickle,html,numpy as np
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
W=ROOT+'/'
db=sqlite3.connect(W+'sacred_graph.db')
u=json.load(open(W+'work/ui.json'))
books=[r[0] for r in db.execute('select book_node from books order by rowid')]
concepts=[r[0] for r in db.execute('select concept_id from concepts order by rowid')]
n=len(books); S=np.load(W+'work/v2/book_disp.npy'); D=1-S; np.fill_diagonal(D,0)
J=np.eye(n)-1/n; Bm=-0.5*J@(D**2)@J
vals,vecs=np.linalg.eigh(Bm); idx=np.argsort(vals)[::-1][:3]
Y=vecs[:,idx]*np.sqrt(np.maximum(vals[idx],1e-9)); Y=Y/Y.std(0)*np.array([1,0.9,0.8]); Y=Y/np.abs(Y).max()*300
T=D/D.max()*620
for it in range(450):
    diff=Y[:,None,:]-Y[None,:,:]; dist=np.linalg.norm(diff,axis=2)+1e-6
    w=1/(T+40)**1.2; np.fill_diagonal(w,0)
    F=(((T-dist)/dist)*w)[:,:,None]*diff
    rep=np.where(dist<34,(34-dist)/dist,0); np.fill_diagonal(rep,0)
    F=F.sum(1)*30+(rep[:,:,None]*diff).sum(1)*0.5
    Y+=np.clip(F,-8,8)*(1-it/500)
Y-=Y.mean(0); Y=Y/np.percentile(np.linalg.norm(Y,axis=1),95)*360
dd=np.linalg.norm(Y[:,None]-Y[None],axis=2); iu=np.triu_indices(n,1)
print('layout: corr(3D distance, dissimilarity) = %.3f'%np.corrcoef(dd[iu],D[iu])[0,1])
Z=np.zeros((n,len(concepts)))
bi={b:i for i,b in enumerate(books)}; ci={c:i for i,c in enumerate(concepts)}
for b,c,z in db.execute('select book_node,concept_id,zscore from book_concepts'): Z[bi[b],ci[c]]=z
CP=np.array([((Y*(np.maximum(Z[:,c],0)**2+1e-6)[:,None]).sum(0)/(np.maximum(Z[:,c],0)**2+1e-6).sum())*0.85 for c in range(len(concepts))])
# tradition-cluster layout
rel=[u['R'][b[1]][0] for b in u['B']]; religions=[r[0] for r in u['R']]; Rn=len(religions)
rel_pos={}
for k,r in enumerate(religions):
    y=1-2*(k+0.5)/Rn; rad=math.sqrt(1-y*y); th=k*2.399963; rel_pos[r]=np.array([math.cos(th)*rad,y,math.sin(th)*rad])*300
bpos=np.zeros((n,3))
for r in religions:
    bis=[i for i in range(n) if rel[i]==r]; spread=30+9*math.sqrt(len(bis))
    for k,i in enumerate(bis):
        if len(bis)==1: off=np.zeros(3)
        else:
            y=1-2*(k+0.5)/len(bis); rad=math.sqrt(max(0,1-y*y)); th=k*2.399963; off=np.array([math.cos(th)*rad,y,math.sin(th)*rad])*spread
        bpos[i]=rel_pos[r]+off
rng=np.random.default_rng(3)
cpos=np.array([((bpos*(np.maximum(Z[:,c],0)+1e-3)[:,None]).sum(0)/(np.maximum(Z[:,c],0)+1e-3).sum())*0.45+rng.normal(0,18,3) for c in range(len(concepts))])
R1=lambda v:[round(float(x),1) for x in v]
for i,b in enumerate(u['B']): b[4]=R1(bpos[i])
for c in range(len(concepts)): u['C'][c][5]=R1(cpos[c])
u['L']=[R1(p) for p in Y]; u['CL']=[R1(p) for p in CP]
open(W+'work/ui.json','w').write(json.dumps(u,ensure_ascii=False,separators=(',',':')))
db.execute('create table if not exists book_layout_similarity(book_node text primary key,x real,y real,z real)'); db.execute('delete from book_layout_similarity')
db.executemany('insert into book_layout_similarity values(?,?,?,?)',[(b,*map(float,Y[i])) for i,b in enumerate(books)])
db.executemany('update books set x=?,y=?,z=? where book_node=?',[(*map(float,bpos[i]),b) for i,b in enumerate(books)])
g=pickle.load(open(W+'work/v2/graph.pkl','rb')); GN,GE=g['GN'],g['GE']
pos={'book:'+b:bpos[i] for i,b in enumerate(books)}; pos.update({'concept:'+c:cpos[i] for i,c in enumerate(concepts)}); pos.update({'religion:'+r:rel_pos[r] for r in religions})
for nd in GN: nd['pos']=pos.get(nd['node_id'],np.zeros(3))
db.executemany('update nodes set x=?,y=?,z=? where node_id=?',[(*map(float,nd['pos']),nd['node_id']) for nd in GN]); db.commit()
def esc(s): return html.escape(str(s),quote=True)
with open(W+'data/sacred_graph.graphml','w',encoding='utf-8') as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<graphml xmlns="http://graphml.graphdrawing.org/xmlns">\n')
    for k,t in [('node_type','string'),('label','string'),('religion','string'),('tradition_family','string'),('theme','string'),('size','double'),('x','double'),('y','double'),('z','double')]: f.write(f'<key id="{k}" for="node" attr.name="{k}" attr.type="{t}"/>\n')
    for k,t in [('edge_type','string'),('weight','double'),('cross_religion','int'),('shared_concepts','string'),('properties','string')]: f.write(f'<key id="{k}" for="edge" attr.name="{k}" attr.type="{t}"/>\n')
    f.write('<graph id="sacred_graph" edgedefault="undirected">\n')
    for nd in GN:
        f.write(f'<node id="{esc(nd["node_id"])}">'+''.join(f'<data key="{k}">{esc(v)}</data>' for k,v in [('node_type',nd['node_type']),('label',nd['label']),('religion',nd['religion'] or ''),('tradition_family',nd['tradition_family'] or ''),('theme',nd['theme'] or ''),('size',nd['size']),('x',round(float(nd['pos'][0]),2)),('y',round(float(nd['pos'][1]),2)),('z',round(float(nd['pos'][2]),2))])+'</node>\n')
    for k,e in enumerate(GE):
        f.write(f'<edge id="e{k+1}" source="{esc(e[0])}" target="{esc(e[1])}"><data key="edge_type">{e[2]}</data><data key="weight">{e[3]}</data><data key="cross_religion">{e[4]}</data><data key="shared_concepts">{esc(e[5] or "")}</data><data key="properties">{esc(e[6] or "")}</data></edge>\n')
    f.write('</graph>\n</graphml>\n')
json.dump(dict(meta=dict(nodes=len(GN),edges=len(GE),algorithm='v2: distinctive concept z-scores + book TF-IDF + LSA (aliases.json) blend; passage-to-passage resonance pairing'),
  nodes=[dict(id=nd['node_id'],type=nd['node_type'],label=nd['label'],religion=nd['religion'],family=nd['tradition_family'],theme=nd['theme'],size=nd['size'],x=round(float(nd['pos'][0]),2),y=round(float(nd['pos'][1]),2),z=round(float(nd['pos'][2]),2),props=nd.get('props',{})) for nd in GN],
  edges=[dict(source=e[0],target=e[1],type=e[2],weight=e[3],cross_religion=e[4],shared_concepts=json.loads(e[5]) if e[5] else None,props=json.loads(e[6]) if e[6] else None) for e in GE]),open(W+'data/sacred_graph.json','w'),ensure_ascii=False)
print('ok')
