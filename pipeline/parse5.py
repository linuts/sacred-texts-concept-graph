import re,html,json,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
W=ROOT+'/'; R=W+'raw/st/'
ST='sacred-texts.com (Internet Sacred Text Archive)'
OUT=[]
def txt(s):
    s=re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>','',s)
    s=re.sub(r'(?i)<br\s*/?>','\n',s); s=re.sub(r'(?i)</(p|h\d|div|li|blockquote|tr)>','\n\n',s)
    s=re.sub(r'<[^>]+>','',s); return html.unescape(s).replace('\xa0',' ')
def norm(t): return re.sub(r'\s+',' ',t).strip()
def clean(t):
    t=re.sub(r'\[[^\]]{0,400}\]','',t)                # editorial brackets
    t=re.sub(r'(?<=[a-z,;:.!?\'"\)])\s?\d{1,3}(?=[\s,.;:]|$)','',t)  # footnote markers after words
    return norm(t)
def pages(key):
    order=json.load(open(R+key+'/_order.json'))
    for l in order:
        f=R+key+'/'+l.replace('/','__')+'.html'
        if os.path.exists(f):
            t=txt(open(f).read())
            t=re.sub(r'(?m)^\s*p\. [\divxlc]+\s*$','',t)
            t=re.split(r'\n\s*Footnotes\s*\n',t)[0]
            yield l.split('/')[-1],t
def paras(t,minlen=40):
    out=[]
    for p in re.split(r'\n\s*\n',t):
        p=clean(p)
        if len(p)<minlen or sum(c.isalpha() for c in p)<0.6*len(p): continue
        if re.search(r'at sacred-texts\.com|^Next:|^Previous:',p): continue
        out.append(p)
    return out
def add(rel,fam,coll,book,ch,vs,text,node,label,src=ST):
    text=norm(text)
    if len(text)<3: return
    OUT.append(dict(religion=rel,tradition_family=fam,collection=coll,book=book,chapter=str(ch),verse=str(vs),text=text,source=src,node=node,node_label=label))
def roman(s):
    v={'I':1,'V':5,'X':10,'L':50,'C':100}; s=s.upper(); t=0
    for i,c in enumerate(s):
        n=v.get(c,0); t+= -n if i+1<len(s) and v.get(s[i+1],0)>n else n
    return t
AB='Abrahamic'
# ---------- Deuterocanon / Apocrypha (KJV)
DC='Catholic & Orthodox Deuterocanon'; KJA='KJV Apocrypha (1611)'
GROUP={'Tobit':('dc:tobjud','Tobit & Judith'),'Judith':('dc:tobjud','Tobit & Judith'),
 'Wisdom':('dc:wis','Wisdom of Solomon'),'Sirach':('dc:sir','Sirach (Ecclesiasticus)'),
 'Baruch':('dc:add','Baruch, Additions to Esther & Daniel, Prayer of Manasseh'),
 'Esther':('dc:add','Baruch, Additions to Esther & Daniel, Prayer of Manasseh'),'Azariah':('dc:add','Baruch, Additions to Esther & Daniel, Prayer of Manasseh'),'Susanna':('dc:add','Baruch, Additions to Esther & Daniel, Prayer of Manasseh'),'Bel':('dc:add','Baruch, Additions to Esther & Daniel, Prayer of Manasseh'),'Manasseh':('dc:add','Baruch, Additions to Esther & Daniel, Prayer of Manasseh'),'Manasses':('dc:add','Baruch, Additions to Esther & Daniel, Prayer of Manasseh'),
 '1 Mac':('dc:1mac','1 Maccabees'),'2 Mac':('dc:2mac','2 Maccabees'),'Tobias':('dc:tobjud','Tobit & Judith'),'Jeremiah':('dc:add','Baruch, Additions to Esther & Daniel, Prayer of Manasseh'),'Esdras':('dc:esd','1 & 2 Esdras (Orthodox / Vulgate appendix)')}
apoc_books=set()
for slug,t in pages('apoc'):
    m=re.search(r'Apocrypha: (.+?) Chapter (\d+)',t)
    if not m: continue
    bk,ch=m.group(1).strip(),int(m.group(2)); apoc_books.add(bk)
    key=next((k for k in GROUP if k in bk),None)
    if not key: continue
    bk={'1 Macabees':'1 Maccabees','2 Macabees':'2 Maccabees','Tobias':'Tobit'}.get(bk,bk)
    node,lab=GROUP[key]
    body=t[m.end():]
    vs=re.split(r'\n\s*(\d{1,3}) ',body)
    for j in range(1,len(vs),2):
        add(DC,AB,KJA,bk,ch,vs[j],vs[j+1],node,lab)
print('apocrypha books',sorted(apoc_books))
# ---------- Early Christian apocrypha & Apostolic Fathers
EC='Early Christian Apocrypha & Apostolic Fathers'; LB='The Lost Books of the Bible (1926 ed. of Hone/Wake)'
LGROUP=[('birth-of-mary|protevangelion|infancy','ec:infancy','Infancy Gospels (Protevangelion, Thomas…)'),
 ('nicodemus|herod-and-pilate|according-to-peter','ec:passion','Gospels of Nicodemus, Peter & Mary'),
 ('clement|barnabas|ignatius|polycarp','ec:fathers','Apostolic Fathers (Clement, Barnabas, Ignatius, Polycarp, Didache)'),
 ('hermas','ec:hermas','Shepherd of Hermas'),
 ('thecla|laodiceans|seneca|abgarus|apostles-creed','ec:acts','Acts of Paul & Thecla and Apocryphal Letters')]
for slug,t in pages('lost'):
    g=next((x for x in LGROUP if re.search(x[0],slug)),None)
    if not g: continue
    title=norm(t.strip().split('\n')[0]).title()[:60]
    parts=re.split(r'\n\s*(?:CHAP\.|CHAPTER|Chapter)\s*([IVXL]+)\.?\s*\n',t)
    if len(parts)<3: parts=['',"I",t]
    for k in range(1,len(parts),2):
        ch=roman(parts[k]); ps=[p for p in re.split(r'\n\s*\n',parts[k+1]) if norm(p)]
        if len(ps)>1 and re.match(r'\s*\d+\s+[A-Z]',ps[0]) and len(norm(ps[0]))<500 and not re.match(r'\s*1\s',ps[0]): ps=ps[1:]   # chapter summary
        v=0
        for p in ps:
            p=clean(p)
            if len(p)<15 or sum(c.isalpha() for c in p)<0.6*len(p): continue
            m=re.match(r'(\d{1,3})\s+(.*)',p)
            if m: v=int(m.group(1)); p=m.group(2)
            else: v+=1
            add(EC,AB,LB,title,ch,v,p,g[1],g[2])
for slug,t in pages('didache'):
    if 'translation' not in slug: continue
    parts=re.split(r'\n\s*(?:CHAPTER|Chapter)\s+([IVXL]+)\.?',t)
    for k in range(1,len(parts),2):
        for n,p in enumerate(paras(parts[k+1],25),1):
            add(EC,AB,'The Didache (tr. C. H. Hoole, 1894)','Didache',roman(parts[k]),n,p,'ec:fathers','Apostolic Fathers (Clement, Barnabas, Ignatius, Polycarp, Didache)')
for slug,t in pages('gmary'):
    for n,p in enumerate(paras(t,25),1):
        if 'Coptic papyrus' in p: continue
        add(EC,AB,'Gospel of Mary (Berlin Codex, excerpts)','Gospel of Mary',1,n,p,'ec:passion','Gospels of Nicodemus, Peter & Mary')
# ---------- Sufism
SU='Sufism'
bookn=0
for slug,t in pages('masnavi'):
    bookn+=1; node='sufi:masnavi'+('1' if bookn<=2 else '2' if bookn<=4 else '3'); lab='Rumi: Masnavi Books '+('I–II' if bookn<=2 else 'III–IV' if bookn<=4 else 'V–VI')
    t=re.sub(r'(?m)\s\d{1,3}\s*$','',t)
    k=0
    chunks=[]
    for blk in re.split(r'\n\s*\n',t):
        lines=[l.strip() for l in blk.split('\n') if l.strip()]
        cur=[]
        for l in lines:
            if re.match(r'(STORY|PROLOGUE|Book )',l) and cur: chunks.append(' '.join(cur)); cur=[]
            cur.append(l)
            if len(cur)>=6 and re.search(r'[.!?;"”]$',l): chunks.append(' '.join(cur)); cur=[]
        if cur: chunks.append(' '.join(cur))
    for p in chunks:
        p=norm(p)
        if len(p)<60 or p.isupper() or 'sacred-texts' in p: continue
        k+=1; add(SU,AB,'The Masnavi (Rumi, tr. E. H. Whinfield 1898)','Masnavi Book '+str(bookn),bookn,k,p,node,lab)
ch=0
for slug,t in pages('alchemy'):
    if not slug.startswith('chapter'): continue
    ch+=1
    for n,p in enumerate(paras(t,50),1): add(SU,AB,'The Alchemy of Happiness (Al-Ghazali, tr. Claud Field 1909)','Alchemy of Happiness',ch,n,p,'sufi:ghazali','Al-Ghazali: The Alchemy of Happiness')
# ---------- Kabbalah
KB='Kabbalah (Jewish Mysticism)'
for slug,t in pages('yetzirah'):
    i=[m.start() for m in re.finditer(r'\n\s*CHAPTER I\.?\s*\n',t)]
    body=t[i[0]:] if i else t
    body=re.split(r'\n\s*(?:NOTES|EXPLANATORY NOTES|THE THIRTY-TWO PATHS)',body)[0]
    parts=re.split(r'\n\s*CHAPTER ([IVX]+)\.?\s*\n',body)
    for k in range(1,len(parts),2):
        secs=re.split(r'\n\s*(\d{1,2})\.\s+',parts[k+1])
        for j in range(1,len(secs),2):
            add(KB,AB,'Sepher Yetzirah (tr. W. W. Westcott 1887)','Sefer Yetzirah',roman(parts[k]),secs[j],clean(secs[j+1]),'kab:yetzirah','Sefer Yetzirah (Book of Formation)')
n=0
for slug,t in pages('zohar'):
    if slug in ('preface',): continue
    for p in paras(t,60):
        n+=1; add(KB,AB,'The Zohar: Bereshith to Lekh Lekha (tr. Nurho de Manhar, 1900–14)','Zohar',slug.replace('-',' ').title()[:50],n,p,'kab:zohar','The Zohar (Bereshith–Lekh Lekha)')
# ---------- Buddhism
BU='Buddhism'; DH='Dharmic'
for slug,t in pages('lotus'):
    c=int(slug.split('-')[1])
    for n,p in enumerate(paras(t,40),1):
        if re.match(r'(?i)chapter [ivxl]+\.?$',p): continue
        add(BU,DH,'Saddharma-Pundarika: The Lotus Sutra (tr. H. Kern, SBE 21, 1884)','Lotus Sutra',c,n,p,'bud:lotus'+('1' if c<=13 else '2'),'Lotus Sutra '+('1–13' if c<=13 else '14–27'))
k=0
for slug,t in pages('gateless'):
    if slug=='start-reading': continue
    k+=1
    for n,p in enumerate(paras(t,25),1):
        add(BU,DH,'The Gateless Gate (Mumonkan, tr. Senzaki & Reps 1934)','Gateless Gate',k,n,p,'bud:gateless','Zen: The Gateless Gate (Mumonkan)')
for key,part in (('milinda1',1),('milinda2',2)):
    k=0
    for slug,t in pages(key):
        if slug in ('introduction',) or 'gatakas' in slug: continue
        k+=1
        for n,p in enumerate(paras(t,50),1):
            add(BU,DH,'The Questions of King Milinda (tr. T. W. Rhys Davids, SBE 35–36)','Milindapanha',f'{part}.{k}',n,p,'bud:milinda','Questions of King Milinda (Milindapañha)')
# ---------- Hinduism
HI='Hinduism'
for slug,t in pages('manu'):
    c=roman(slug.split('-')[1])
    vs=re.split(r'\n\s*(\d{1,3})\.\s+',t)
    for j in range(1,len(vs),2):
        add(HI,DH,'The Laws of Manu (tr. G. Bühler, SBE 25, 1886)','Manusmriti',c,vs[j],clean(vs[j+1]),'hin:manu'+('1' if c<=6 else '2'),'Laws of Manu '+('1–6' if c<=6 else '7–12'))
vbook=0; started=False
for slug,t in pages('vishnu'):
    if slug.startswith('chapter-i') and re.match(r'chapter-i(-\d+)?$',slug): vbook+=1; started=True
    if not started or not slug.startswith('chapter'): continue
    m=re.search(r'CHAP\. ([IVXL]+)',t); c=roman(m.group(1)) if m else 0
    ps=paras(t,60)
    if ps and len(ps)>1 and not re.match(r'[A-ZÁ]{3,}',ps[0]): ps=ps[1:]   # chapter synopsis
    for n,p in enumerate(ps,1):
        add(HI,DH,'The Vishnu Purana (tr. H. H. Wilson, 1840)','Vishnu Purana Book '+str(vbook),f'{vbook}.{c}',n,p,'hin:vishnu'+('1' if vbook<=3 else '2'),'Vishnu Purana '+('Books 1–3' if vbook<=3 else 'Books 4–6'))
for slug,t in pages('atharva'):
    m=re.match(r'book-(\d+)-hymn-(\d+)',slug)
    if not m: continue
    b,h=int(m.group(1)),int(m.group(2))
    vs=re.split(r'(?m)^\s*(\d{1,3})(?=[A-Z“"‘\'(])',t)
    for j in range(1,len(vs),2):
        add(HI,DH,'Hymns of the Atharva Veda (tr. R. T. H. Griffith, 1895)','Atharva Veda Book '+str(b),f'{b}.{h}',vs[j],clean(vs[j+1]),'hin:atharva'+('1' if b<=7 else '2' if b<=13 else '3'),'Atharva Veda '+('1–7' if b<=7 else '8–13' if b<=13 else '14–20'))
for slug,t in pages('sama'):
    vs=re.split(r'(?m)^\s*(\d{1,3})\.\s*(?=[A-Z])',t)
    for j in range(1,len(vs),2):
        v=clean(vs[j+1])
        if 15<len(v)<1500: add(HI,DH,'Hymns of the Samaveda (tr. R. T. H. Griffith, 1895)','Sama Veda','',vs[j],v,'hin:sama','Sama Veda')
c=0
for slug,t in pages('hatha'):
    if not slug.startswith('chapter'): continue
    c+=1
    vs=[]
    for p in re.split(r'\n\s*\n',t):
        p=norm(p)
        if '||' in p or re.search(r'[\u0900-\u097F]',p) or len(p)<30: continue
        m=re.search(r'\s(\d{1,3})\.$',p)
        if m: vs+=['',m.group(1),p[:m.start()]]
    for j in range(1,len(vs),3):
        add(HI,DH,'Hatha Yoga Pradipika (tr. Pancham Sinh, 1914)','Hatha Yoga Pradipika',c,vs[j],vs[j+1],'hin:hatha','Hatha Yoga Pradipika')
# ---------- I Ching
k=0
for slug,t in pages('iching'):
    if not re.search(r'-hexagram$',slug): continue
    k+=1
    for n,p in enumerate(paras(t,30),1):
        add('Confucianism','East Asian','The I Ching (Yi King, tr. James Legge, SBE 16, 1882)','I Ching',k,n,p,'cfu:iching','I Ching (Book of Changes)')
# ---------- Nihongi
for key,part in (('nihon0',1),('nihon1',1),('nihon2',2),('nihon3',2)):
    for slug,t in pages(key):
        for n,p in enumerate(paras(t,60),1):
            add('Shinto','East Asian','Nihongi: Chronicles of Japan (tr. W. G. Aston, 1896)','Nihongi',key[-1],n,p,'shi:nihongi'+str(part),'Nihongi (Chronicles of Japan) '+('I' if part==1 else 'II'))
# ---------- Chaldean Oracles
for slug,t in pages('chaldean'):
    if slug in ('preface','introduction'): continue
    for n,p in enumerate(paras(t,25),1):
        add('Chaldean Oracles (Theurgy)','Esoteric, Gnostic & Mystery','The Chaldaean Oracles of Zoroaster (ed. W. W. Westcott, 1895)','Chaldean Oracles',slug.replace('-',' ').title()[:40],n,p,'chaldean','Chaldean Oracles')
json.dump(OUT,open(W+'work/p_canon.json','w'),ensure_ascii=False)
from collections import Counter
print(len(OUT))
for k,v in Counter((p['religion'],p['node_label']) for p in OUT).items(): print(v,k)
