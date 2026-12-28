# Organic, story-agnostic pair detectors. Nothing here names a story, event, verse or religion.
#  differing(ta,tb,fa,fb) -> (True, detail) when two closely matched passages share an anchor (a named figure or
#      alias group) but each names other figures, or gives different counts, that the other does not.
#  stance(ta,tb,df,N)     -> (True, detail) when a shared content word is explicitly negated/forbidden on one side
#      and plainly affirmed on the other.
import re
import unicodedata
# letters in any script, so transliterated names with diacritics (Mahāvīra, Bahá'u'lláh, Ahura Mazdā) are whole words
WORD=re.compile(r"[^\W\d_][^\W_'’-]*(?:['’-][^\W\d_]+)*|\d+|[.,;:!?()]")
def fold(w): return ''.join(c for c in unicodedata.normalize('NFKD',w) if not unicodedata.combining(c)).lower()
NEG=set('not no never neither nor none nothing without cannot nay forbid forbids forbidden forbade refrain abstain devoid'.split())
NEG2={("do","not"),("shall","not"),("must","not"),("should","not"),("did","not"),("does","not"),("free","from")}
NEGPFX=('un','im','in','non','dis')
NEGSFX=('al','able','ible','ent','ant','ive','ful','ous','born','known','ending','changing','created','made')
BRIDGE=set('be been being the a an to any at all have has had he him it they i we you ye thou is are was were his its their them so ever yet more also either even'.split())
FUNC=set('''a about above after again against all also am an and any are as at be because been before being below between both but by can could did do does doing down during each even ever every few for from further had has have having he her here hers him his how i if in into is it its just let lo me more most my no nor not now o oh of off on once only or other our out over own same say says said shall she should so some such than that the their them then there these they this those through thus to too under until up upon us very was we were what when where which while who whom why will with would yea yet you your thee thou thy thine ye unto hath doth shalt art behold verily one also may might many much said saith came went come go made make thing things man men day days time great good'''.split())
CAPSTOP=set('''I And The But For Then When Now Thus So He She It They We You Thou Ye His Her Their Our Your My Thy O Oh Lo Behold Verily Yea Nay This That These Those There Here What Who Whom Which Whose Why How If In On At To Of By With From As Let Is Are Was Were Be All Every No Not Neither Nor Therefore Wherefore Moreover Also Even Yet Since While After Before Amen Chapter Book Verse Section Part Question Answer Hymn Canto Psalm A An Or Said Says Saith God Lord LORD Allah Christ'''.split())
TITLES=set('''lord god gods goddess king queen prince father mother son sons daughter spirit holy heaven heavens hell fire paradise sabbath temple church law word name guru master messenger apostle prophet prophets pause saint saints angel angels devil satan creator truth light self soul one most high almighty allah hebrew greek latin book scripture gospel vol hadith imam chapter verse narrated reported said'''.split())
NUMW={'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11,'twelve':12,'twenty':20,'thirty':30,'forty':40,'fifty':50,'seventy':70,'hundred':100,'thousand':1000,'third':3,'seventh':7}
def stem(w):
    w=fold(w)
    if len(w)<=4: return w
    for s in ('ings','ing','eth','est','ied','ies','ed','es','s','ly'):
        if w.endswith(s) and len(w)-len(s)>=3:
            w=w[:-len(s)]+('y' if s in ('ied','ies') else ''); break
    if w.endswith('e') and len(w)>4: w=w[:-1]
    return w
def toks(t): return WORD.findall(re.sub(r'^\s*\d+[.)]\s*','',t))
PROPER=set()
ATTR=re.compile(r"^[^:]{3,80}?(?:(?:narrated|reported|said|says|related|transmitted)[^:]{0,40})?:s*",re.I)
def body(t):
    # drop a leading attribution header ("Narrated X:", "X reported:"), which names transmitters, not participants
    m=ATTR.match(t)
    return t[m.end():] if m and re.search(r"narrat|report|relat|transmit|authority",m.group(0),re.I) else t
def names(t,fig_surfaces=()):
    tk=toks(body(t)); out=set(); start=True
    for k,w in enumerate(tk):
        if w in '.;:!?(': start=True; continue
        if w[0].isupper() and len(w)>2 and w not in CAPSTOP and not start:
            w=w[:-2] if w.endswith(("'s","’s")) else w.strip("'’")
            f=fold(w)
            if (f in PROPER or not PROPER) and f not in TITLES: out.add(f)
        start=False
    return out
def numbers(t):
    out=set()
    for w in toks(t):
        lw=w.lower()
        if lw in NUMW: out.add(NUMW[lw])
        elif w.isdigit() and len(w)<=4: out.add(int(w))
    return out
def _canon(ns,fig):
    # fig: {surface -> group id} for figure aliases in this passage; map aliased names to their group
    f={k.lower():v for k,v in fig.items()}
    return {f.get(n,n) for n in ns}
def dup(ta,tb):
    a={w.lower() for w in toks(ta) if w.isalpha()}; b={w.lower() for w in toks(tb) if w.isalpha()}
    return len(a&b)/max(1,min(len(a),len(b)))>=0.7
def pretty(s): return re.sub(r'\(\s+','(',re.sub(r'\s+([.,;:!?)’\'])',r'\1',s)).strip(' ,;:')
def differing(ta,tb,figa=None,figb=None):
    figa=figa or {}; figb=figb or {}
    na=_canon(names(ta),figa)|set(figa.values()); nb=_canon(names(tb),figb)|set(figb.values())
    shared=na&nb
    if not shared or len(shared)/max(1,len(na|nb))<0.15: return False,''
    oa=[x for x in na-nb if not x.startswith(('FIG_','ROLE_','CONCEPT_','PLACE_'))]; ob=[x for x in nb-na if not x.startswith(('FIG_','ROLE_','CONCEPT_','PLACE_'))]
    # spelling variants of one name (transliterations) are not different people
    from difflib import SequenceMatcher as _SM
    va={x for x in oa if any(_SM(None,x,y).ratio()>=0.55 for y in ob)}; vb={y for y in ob if any(_SM(None,x,y).ratio()>=0.55 for x in oa)}
    oa=sorted(set(oa)-va); ob=sorted(set(ob)-vb)
    if oa and ob and len(oa)<=4 and len(ob)<=4: return True,'names: '+', '.join(oa[:4])+' vs '+', '.join(ob[:4])
    ca,cb=numbers(ta)-{1},numbers(tb)-{1}
    if ca and cb and not (ca&cb) and len(ca)<=3 and len(cb)<=3:
        return True,'numbers: '+', '.join(map(str,sorted(ca)))+' vs '+', '.join(map(str,sorted(cb)))
    return False,''
def _occ(t):
    # stem -> list of (negated?, snippet)
    tk=[w for w in toks(t)]; low=[w.lower() for w in tk]; occ={}
    for k,w in enumerate(low):
        if not w.isalpha() or w in FUNC or w in NEG or len(w)<4: continue
        neg=False; j=k-1; steps=0
        while j>=0 and steps<4:
            x=low[j]
            if x in NEG or (j>0 and (low[j-1],x) in NEG2): neg=True; break
            if x not in BRIDGE: break
            j-=1; steps+=1
        base=w; pre=None
        for px in NEGPFX:
            if w.startswith(px) and len(w)-len(px)>=4 and w.endswith(NEGSFX): pre=w[len(px):]; break
        near=any(x in NEG for x in low[max(0,k-6):k])  # a negation nearby but outside strict scope: ambiguous
        snip=pretty(' '.join(tk[max(0,k-4):k+2]))
        if near and not neg: neg=None
        occ.setdefault(stem(base),[]).append((neg,snip))
        if pre: occ.setdefault(stem(pre),[]).append((True,snip))
    return occ
def stance(ta,tb,df,N,maxdf=0.006):
    oa,ob=_occ(ta),_occ(tb)
    content=[s for s in set(oa)&set(ob) if 3<=df.get(s,0)<=0.02*N]
    if not content or (len(content)<2 and df.get(content[0],0)>0.003*N): return False,''
    best=None
    for s in set(oa)&set(ob):
        # pairs that share several content words may contrast on a broader concept word (self, desire, virtue)
        if df.get(s,0)>(maxdf if len(content)<3 else 0.015)*N or df.get(s,0)<3: continue
        na=any(n is True for n,_ in oa[s]); pa=any(n is False for n,_ in oa[s]); nb=any(n is True for n,_ in ob[s]); pb=any(n is False for n,_ in ob[s])
        if any(n is None for n,_ in oa[s]+ob[s]): continue
        if na and not pa and pb and not nb: cand=(df.get(s,0),'“'+next(x for n,x in oa[s] if n is True)+'” vs “'+next(x for n,x in ob[s] if n is False)+'”')
        elif nb and not pb and pa and not na: cand=(df.get(s,0),'“'+next(x for n,x in oa[s] if n is False)+'” vs “'+next(x for n,x in ob[s] if n is True)+'”')
        else: continue
        if best is None or cand[0]<best[0]: best=cand
    return (True,best[1]) if best else (False,'')
