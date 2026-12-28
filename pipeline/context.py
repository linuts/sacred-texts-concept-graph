# v4 page data packer: ui.json + passage pool (with neighbours + alias hits) + per-bridge passage pairs + alias lookup + organically discovered pairs (discover.py)
# No story lists or benchmark data are packed: the offline validation suite never reaches the Page.
# Output: work/page_data.json  (embedded verbatim in the Page as RAW)
import json,pickle,sys
import numpy as np
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
W=ROOT+'/'
ML=int(sys.argv[1]) if len(sys.argv)>1 else 150; NL=int(sys.argv[2]) if len(sys.argv)>2 else 55
import sqlite3
LABEL={1:'Parallel account · differing details',2:'Contrasting stance'}
exec(open(W+'pipeline/aliaslib.py').read()); _,amatch=load_aliases(W+'data/aliases.json')
d=pickle.load(open(W+'work/v2/prep.pkl','rb')); P,alias=d['P'],d['alias']
u=json.load(open(W+'work/ui.json')); pj=json.load(open(W+'work/v2/pairs.json'))
AL=json.load(open(W+'data/aliases.json'))['groups']; R=[r[0] for r in u['R']]; RI={r:i for i,r in enumerate(R)}
bkey=[p['book'] for p in P]
def cut(t,n): t=' '.join(t.split()); return t if len(t)<=n else t[:n].rsplit(' ',1)[0]+'…'
def short(p): ch=str(p.get('chapter') or ''); vs=str(p.get('verse') or ''); return (ch+':'+vs if ch not in ('','None') else vs)[:24]
DSC=json.load(open(W+'work/v2/discover.json'))['pairs']; DL=int(sys.argv[3]) if len(sys.argv)>3 else 260
db=sqlite3.connect(W+'sacred_graph.db'); BID={r[0]:k for k,r in enumerate(db.execute('select book_node from books order by rowid'))}
PB={pid:BID.get(n,-1) for pid,n in db.execute('select passage_id,book_node from passages')}
DSET={x[k] for x in DSC for k in ('a','b')}
pool=sorted(set(pj['xi'].values())|{x[k] for e in pj['pairs'] for x in e['pairs'] for k in ('a','b')}|DSET)
BASE=set(pool)-DSET|{x[k] for e in pj['pairs'] for x in e['pairs'] for k in ('a','b')}|set(pj['xi'].values())
PI={p:i for i,p in enumerate(pool)}
LP=[]; LPI={}
AIDS=[]; AGI={}
def gidx(g):
    if g not in AGI: AGI[g]=len(AIDS); AIDS.append(g)
    return AGI[g]
XP=[]
for i in pool:
    p=P[i]; lab=cut(p['book'],48)
    if lab not in LPI: LPI[lab]=len(LP); LP.append(lab)
    big=i in BASE; txt=cut(p['text'],ML if big else DL); nl=NL if big else 50
    prv=P[i-1] if i>0 and bkey[i-1]==bkey[i] else None; nxt=P[i+1] if i+1<len(P) and bkey[i+1]==bkey[i] else None
    hits=[]; seen=set()
    for g,surfs in sorted(amatch(txt,p['religion']).items()):
        for s in surfs:
            if (g,s) in seen or s not in txt: continue
            seen.add((g,s)); hits.append([gidx(g),s])
    e=[short(prv) if prv else '',cut(prv['text'],nl) if prv else '',LPI[lab],short(p),txt,short(nxt) if nxt else '',cut(nxt['text'],nl) if nxt else '']
    if hits: e.append(hits)
    XP.append(e)
XI={k:PI[v] for k,v in pj['xi'].items()}
# per-edge pairs, aligned to ui E order
DT=['']; DTI={'':0}
def swapdet(det):
    if ' vs ' not in det: return det
    h,t=det.split(': ',1) if det.split(' vs ')[0].count(': ') and not det.startswith('“') else ('',det)
    l,r_=t.split(' vs ',1); return (h+': ' if h else '')+r_+' vs '+l
def dti(det):
    if det not in DTI: DTI[det]=len(DT); DT.append(det)
    return DTI[det]
emap={(e['a'],e['b']):e for e in pj['pairs']}; emap.update({(e['b'],e['a']):e for e in pj['pairs']})
E=[]; nf=0
for e in u['E']:
    pe=emap.get((e[0],e[1])); out=[]
    if pe:
        sw=pe['a']!=e[0]
        for x in pe['pairs']:
            a,b=(x['b'],x['a']) if sw else (x['a'],x['b'])
            det=x.get('detail','') if x['flag'] else ''
            if sw: det=swapdet(det)
            dti(det)
            out.append([x['ci'],PI[a],PI[b],int(x['score']),int(x['flag'])]+([DTI[det]] if DTI[det] else []))
            nf+=x['flag']>0
    E.append(list(e[:4])+[out])
# alias lookup table: label + exemplar equivalents (tradition index, -1 = all traditions)
AG=[]
for g in AIDS:
    a=AL[g]['aliases']; ex=[]
    if '*' in a: ex+=[[-1,t] for t in a['*'][:3]]
    for t,terms in a.items():
        if t=='*' or t not in RI: continue
        ex.append([RI[t],terms[0]])
        if len(ex)>=11: break
    AG.append([AL[g]['label'],AL[g].get('category',''),ex])
FL={str(k):v for k,v in LABEL.items()}
# organically discovered pairs across the whole library: [poolA, poolB, bookA, bookB, score, flag, detIdx]
OG=[[PI[x['a']],PI[x['b']],PB.get(P[x['a']]['passage_id'],-1),PB.get(P[x['b']]['passage_id'],-1),int(x['score']),int(x['flag']),dti(x.get('detail',''))] for x in DSC]
out=dict(u); out['E']=E; out.update(XP=XP,XI=XI,LP=LP,AG=AG,FL=FL,DT=DT,OG=OG)
s=json.dumps(out,ensure_ascii=False,separators=(',',':'))
s=s.replace(chr(96),'ʿ'); assert '${' not in s and chr(96) not in s
open(W+'work/page_data.json','w').write(s)
sz={k:len(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()) for k,v in out.items()}
print('pool',len(XP),'xi',len(XI),'flagged pairs',nf,'alias groups',len(AG),'discovered',len(OG),'bytes',len(s.encode()),sz)
