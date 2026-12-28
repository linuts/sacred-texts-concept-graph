# Stage 1 of the v2 pipeline: clean passages, tag concepts (concepts.py), match aliases (aliases.json),
# score passage quality, and build normalized text for the semantic model. Output: work/v2/prep.pkl
import json,re,html,os,pickle,time
from collections import defaultdict,Counter
from multiprocessing import Pool
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
W=ROOT+'/'; os.makedirs(W+'work/v2',exist_ok=True)
exec(open(W+'pipeline/concepts.py').read())
t0=time.time()
P=json.load(open(W+'work/p_final.json'))+json.load(open(W+'work/p_fringe.json'))+json.load(open(W+'work/p_canon.json'))
ST='sacred-texts.com (Internet Sacred Text Archive)'
SCHOL=re.compile(r"\b(?:commentator|commentary|translat(?:e|ed|ion|or|ors)|Sanskrit|MSS?\b|the text reads|Cf\.|cf\.|see note|ibid|Introduction|edition|manuscripts?|footnote|Pâli|Comm\.|scholiast|Brâhm\. |\bp\. \d)",re.I)
out=[]
for p in P:
    t=html.unescape(re.sub(r'<[^>]+>','',p['text'])); t=re.sub(r'\s+',' ',t).strip()
    letters=sum(ch.isalpha() for ch in t)
    if len(t)<3 or letters<0.55*len(t): continue
    if p['source']==ST and p['religion']!='Sikhism' and p['tradition_family']!='Strange & Fringe' and SCHOL.search(t): continue
    p['text']=t
    if p['node']=='bukhari:0-0': p['node']='bukhari:1-8'; p['node_label']='Sahih al-Bukhari: Books 1–8 (Revelation…)'
    if p['node']=='muslim:0-0': p['node']='muslim:1-4'
    out.append(p)
P=out
lab={}
for p in P: lab.setdefault(p['node'],p['node_label'])
for i,p in enumerate(P): p['node_label']=lab[p['node']]; p['passage_id']=f'SG{i+1:06d}'; p['words']=len(p['text'].split())
print('passages',len(P),round(time.time()-t0,1),'s')
# ---------- aliases
AL=json.load(open(W+'data/aliases.json'))['groups']
glob_ci=defaultdict(set); glob_cs=defaultdict(set); scoped=defaultdict(lambda:defaultdict(set))  # term->groups
for gid,g in AL.items():
    ex=set(g.get('exact',[])); sc=set(g.get('scoped_only',[]))
    for trad,terms in g['aliases'].items():
        for t in terms:
            if t in sc: scoped[trad][(t if t in ex else t.lower(), t in ex)].add(gid)
            elif t in ex: glob_cs[t].add(gid)
            else: glob_ci[t.lower()].add(gid)
def alt(terms): return r'(?<![\w])(?:'+'|'.join(re.escape(t) for t in sorted(terms,key=len,reverse=True))+r')(?![\w])'
RX_CI=re.compile(alt(glob_ci),re.I); RX_CS=re.compile(alt(glob_cs))
RX_SC={}
for trad,d in scoped.items():
    ci=[t for (t,e) in d if not e]; cs=[t for (t,e) in d if e]
    RX_SC[trad]=(re.compile(alt(ci),re.I) if ci else None, re.compile(alt(cs)) if cs else None, d)
AW={gid:g.get('weight',1.0) for gid,g in AL.items()}
# ---------- quality
HDR=re.compile(r'^(?:chapter|book|section|part|canto|surah?|hymn|psalm|lesson|paper|discourse|lecture|division|fargard|yasna|tablet|plate|stanza|sutra|sloka)\b[\s\dIVXLCDMivxlcdm.:,\-—–]*[A-Z]?',re.I)
GEN=re.compile(r'\b(?:begat|begot|the sons? of|daughters? of|son of|were born|generations of)\b',re.I)
CIT=re.compile(r'\b(?:cf\.|ibid|op\. cit|ps\.|gen\.|exod\.|deut\.|isa\.|matt\.|vol\.|p\. ?\d|pp\. ?\d|ch\. ?\d|v\. ?\d)|\(\s*[IVXLC]+\.?,? ?\d|[a-z]\d{1,3}\b',re.I)
def quality(t,ntags):
    L=len(t)
    q=0.0 if L<30 else 0.25 if L<50 else 0.65 if L<70 else 1.0 if L<=350 else 0.85 if L<=600 else 0.65
    if HDR.match(t) and L<140: q*=0.25
    g=len(GEN.findall(t))
    if g>=2: q*=0.35
    elif g==1 and L<120: q*=0.7
    words=t.split()
    if len(words)>6:
        caps=sum(1 for w in words[1:] if w[:1].isupper())/(len(words)-1)
        if caps>0.42: q*=0.5
        elif caps>0.3: q*=0.8
    dig=sum(ch.isdigit() for ch in t)/max(1,L)
    if dig>0.05: q*=0.6
    if len(CIT.findall(t))>=2: q*=0.6
    if not re.search(r'[.!?;"”’\')\]]$',t): q*=0.85
    if t[:1].islower(): q*=0.85
    q*= 0.75 if ntags==0 else 0.92 if ntags==1 else 1.0 if ntags==2 else 1.06
    return round(min(1.0,q),3)
# ---------- normalisation for the semantic model
ARCH=[(r'\b(?:thee|thou|ye)\b','you'),(r'\b(?:thy|thine)\b','your'),(r'\bhath\b','has'),(r'\bhast\b','have'),(r'\bdoth\b','does'),(r'\bdost\b','do'),(r'\bshalt\b','shall'),(r'\bwilt\b','will'),(r'\bsaith\b','says'),(r'\bunto\b','to'),(r'\bspake\b','spoke'),(r'\bwast\b','was'),(r'\bknoweth\b','knows')]
ARCH=[(re.compile(a,re.I),b) for a,b in ARCH]
STOP=set('''a about above after again against all also am an and any are aren as at be because been before being below between both but by can cannot could did do does doing down during each even ever every few for from further had has have having he her here hers herself him himself his how i if in into is it its itself just let lo me more most must my myself no nor not now o oh of off on once only or other our ours ourselves out over own same say says said shall she should so some such than that the their theirs them themselves then there these they this those through thus to too under until up upon us very was we were what when where which while who whom why will with would yea yet you your yours yourself yourselves behold verily therefore wherefore whereas hence thereof therein thereby lord narrated came come cometh went go goeth one two three things thing made make great also like may might many much well thereupon whosoever whoso shalt hast hath art unto saying spake answered chapter verse book ch'''.split())
TOK=re.compile(r"[a-z]+")
def stem(w):
    if len(w)<=4: return w
    for s in ('ings','ing','eth','est','edst','ed','es','s','ly'):
        if w.endswith(s) and len(w)-len(s)>=3:
            w=w[:-len(s)]; break
    if w.endswith('e') and len(w)>4: w=w[:-1]
    return w
CRE=[(i,re.compile(c[3],re.I)) for i,c in enumerate(CONCEPTS)]
def work(args):
    t,rel=args
    tags=[]
    for ci,rx in CRE:
        n=len(rx.findall(t))
        if n: tags.append((ci,n))
    al=Counter()
    for m in RX_CI.finditer(t):
        for g in glob_ci[m.group(0).lower()]: al[g]+=1
    for m in RX_CS.finditer(t):
        for g in glob_cs[m.group(0)]: al[g]+=1
    for key in (rel,'*'):
        if key in RX_SC:
            rci,rcs,d=RX_SC[key]
            if rci:
                for m in rci.finditer(t):
                    for g in d.get((m.group(0).lower(),False),()): al[g]+=1
            if rcs:
                for m in rcs.finditer(t):
                    for g in d.get((m.group(0),True),()): al[g]+=1
    s=t.lower()
    for a,b in ARCH: s=a.sub(b,s)
    toks=[stem(w) for w in TOK.findall(s) if w not in STOP and len(w)>2]
    toks+= [f'c_{CONCEPTS[ci][0]}' for ci,n in tags for _ in range(min(n,2))]
    toks+= [f'a_{g.lower()}' for g,n in al.items() for _ in range(max(1,round(AW[g]*min(n,2))))]
    return tags,dict(al),quality(t,len(tags)),' '.join(toks)
if __name__=='__main__':
    with Pool(8) as pool: R=pool.map(work,[(p['text'],p['religion']) for p in P],chunksize=500)
    tags=[r[0] for r in R]; alias=[r[1] for r in R]; qual=[r[2] for r in R]; norm=[r[3] for r in R]
    print('tagged',sum(1 for t in tags if t),'alias-hit passages',sum(1 for a in alias if a),round(time.time()-t0,1),'s')
    pickle.dump(dict(P=P,tags=tags,alias=alias,qual=qual,norm=norm),open(W+'work/v2/prep.pkl','wb'))
    ac=Counter(g for a in alias for g in a); print('top alias groups',ac.most_common(12)); print('least',ac.most_common()[-8:])
    import statistics; print('quality median',statistics.median(qual),'share<0.4',round(sum(q<0.4 for q in qual)/len(qual),3))
