import json,re,os,html
from collections import Counter
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
RAW=ROOT+'/raw/st'
P=json.load(open(ROOT+'/work/p_part1.json'))
def norm(t):
    t=html.unescape(t).replace('\u00a0',' '); return re.sub(r'\s+',' ',t).strip()
def add(rel,fam,coll,book,ch,vs,text,src,node,label):
    text=norm(text)
    if len(text)<15: return
    P.append(dict(religion=rel,tradition_family=fam,collection=coll,book=book,chapter=str(ch),verse=str(vs),text=text,source=src,node=node,node_label=label))
def load(key,slug):
    return open(f'{RAW}/{key}/'+slug.replace('/','__')+'.html',encoding='utf-8').read()
def order(key): return json.load(open(f'{RAW}/{key}/_order.json'))
def clean_html(s):
    s=re.sub(r'<a href="#fn[^"]*"[^>]*>.*?</a>','',s)
    s=re.sub(r'<a[^>]*>\s*p\.\s*\d+\s*</a>','',s)
    s=re.sub(r'<a></a>','',s); s=re.sub(r'<sup>.*?</sup>','',s)
    s=re.sub(r'\[\d+\]','',s)
    return s
def blocks(s):
    """return list of (kind,text) kind in h,p ; with <br> -> \n"""
    s=clean_html(s)
    s=re.sub(r'<br\s*/?>','\n',s)
    s=re.sub(r'<(h[1-6])[^>]*>(.*?)</\1>',lambda m:'\n\x01H'+re.sub(r'<[^>]+>','',m.group(2))+'\x02\n',s,flags=re.S)
    s=re.sub(r'</?p[^>]*>|<hr[^>]*>|</?div[^>]*>|</?b>|</?blockquote[^>]*>','\x03',s)
    s=re.sub(r'<[^>]+>','',s)
    out=[]
    for part in re.split(r'[\x03]|(?=\n\x01H)|(?<=\x02\n)',s):
        part=part.strip()
        if not part: continue
        if part.startswith('\x01H'): out.append(('h',norm(part[2:].replace('\x02',''))))
        else:
            t=html.unescape(part).replace('\u00a0',' ')
            t='\n'.join(re.sub(r'[ \t]+',' ',l).strip() for l in t.split('\n')).strip()
            if not t or re.fullmatch(r'p\.\s*\d+',t): continue
            out.append(('p',t))
    # merge page-split paragraphs
    merged=[]
    for k,t in out:
        if k=='p' and merged and merged[-1][0]=='p' and not re.search(r'[.!?\'"’”)\]:;|*]\s*$',merged[-1][1]) and not re.match(r'^(\d+\.|\[)',t):
            merged[-1]=('p',merged[-1][1]+' '+t)
        else: merged.append((k,t))
    return merged
def chunk(t,maxlen=700):
    t=norm(t)
    if len(t)<=maxlen: return [t]
    sents=re.split(r'(?<=[.!?;])\s+(?=[A-Z\'"‘“(])',t); out=[]; cur=''
    for x in sents:
        if cur and len(cur)+len(x)>maxlen*0.85: out.append(cur); cur=x
        else: cur=(cur+' '+x).strip()
    if cur: out.append(cur)
    return out
def isnote(t): return t.startswith('[') or t.startswith('Footnotes') or re.match(r'^\d+:\d+',t) is not None
def verse_split(t,minlen=120):
    # split at (N) verse markers
    parts=re.sub(r'(\(\d{1,3}\))\s+',lambda m:m.group(1)+'\x00',norm(t)).split('\x00'); out=[]; cur=''
    for x in parts:
        cur=(cur+' '+x).strip()
        if len(cur)>=minlen: out.extend(chunk(cur)); cur=''
    if cur:
        if out and len(cur)<60: out[-1]+=' '+cur
        else: out.append(cur)
    return out
def roman(r):
    v={'I':1,'V':5,'X':10,'L':50,'C':100}; t=0
    for i,c in enumerate(r):
        t+= -v[c] if i+1<len(r) and v[r[i+1]]>v[c] else v[c]
    return t

ST='sacred-texts.com (Internet Sacred Text Archive)'
# ---------- Sikh: Guru Granth Sahib
GG={'jup':'nitnem','so-dar':'nitnem','so-purakh':'nitnem','sohila':'nitnem'}
g1=['siree-raag','raag-maajh','raag-gauree']; g2=['raag-aasaa','raag-goojaree','raag-dayv','raag-bihaagra','raag-wadahans','raag-sorat-h']
g3=['raag-dhanaasaree','raag-jaitsree','raag-todee','raag-bairaaree','raag-tilang','raag-soohee','raag-bilaaval','raag-gond']
g4=['raag-raamkalee','raag-nat-naaraayan','raag-maale-gaaura','raag-maaroo','raag-tukhaari']
g5=['raag-kaydaaraa','raag-bhairao','raag-basant','raag-saarang','raag-malaar','raag-kaanraa','raag-kalyaan','raag-prabhaatee','raag-jaijaavantee']
LAB={'nitnem':'Guru Granth Sahib: Japji, So Dar, Sohila','raag1':'Guru Granth Sahib: Siree Raag–Gauree','raag2':'Guru Granth Sahib: Aasaa–Sorat’h','raag3':'Guru Granth Sahib: Dhanaasaree–Gond','raag4':'Guru Granth Sahib: Raamkalee–Tukhaari','raag5':'Guru Granth Sahib: Kaydaaraa–Jaijaavantee','shaloks':'Guru Granth Sahib: Shaloks, Swaiyas & Closing'}
for g,lst in (('raag1',g1),('raag2',g2),('raag3',g3),('raag4',g4),('raag5',g5)):
    for x in lst: GG[x]=g
for si,slug in enumerate(order('granth')):
    sec=slug.split('/')[-1]; grp=GG.get(sec,'shaloks')
    bl=blocks(load('granth',slug)); title=next((t for k,t in bl if k=='h' and 'Granth' in t),sec).replace('Shri Guru Granth Sahib: ','')
    text=' '.join(t for k,t in bl if k=='p')
    text=norm(text)
    pieces=re.split(r'(?<=\|\|)\s+(?=[^|])',text); cur=''; n=0
    for x in pieces:
        cur=(cur+' '+x).strip()
        if len(cur)>=220:
            for c in chunk(cur,800): n+=1; add('Sikhism','Dharmic','Sri Guru Granth Sahib (Sant Singh Khalsa tr.)',f'Guru Granth Sahib – {title}',si+1,n,c,ST,'sikh:'+grp,LAB[grp])
            cur=''
    if cur: n+=1; add('Sikhism','Dharmic','Sri Guru Granth Sahib (Sant Singh Khalsa tr.)',f'Guru Granth Sahib – {title}',si+1,n,cur,ST,'sikh:'+grp,LAB[grp])
# ---------- Shinto: Kojiki
ki=0
for slug in order('kojiki'):
    sec=slug.split('/')[-1]
    if not sec.startswith('section-'): continue
    ki+=1; bl=blocks(load('kojiki',slug)); n=0
    head=next((t for k,t in bl if k=='h' and 'SECT' in t.upper()),sec)
    for k,t in bl:
        if k!='p' or isnote(t): continue
        for c in chunk(t): n+=1; add('Shinto','East Asian','Kojiki (B. H. Chamberlain 1882)','Kojiki – '+head.strip('[]. '),ki,n,c,ST,'shinto:kojiki','Kojiki (Records of Ancient Matters)')
# ---------- Jainism
SKIPJ=re.compile(r'(introduction|preface|contents|title|index|transliteration|errata|abbreviation|translation-of|program)')
for key,src_coll in (('jain1','Jaina Sutras Part I (Hermann Jacobi, SBE 22)'),('jain2','Jaina Sutras Part II (Hermann Jacobi, SBE 45)')):
    ci=0
    for slug in order(key):
        sec=slug.split('/')[-1]
        if SKIPJ.search(sec): continue
        if key=='jain1': node,lab,coll=(('jain:acaranga','Acaranga Sutra','Ācārāṅga Sūtra') if sec.startswith('book-') else ('jain:kalpa','Kalpa Sutra','Kalpa Sūtra'))
        else: node,lab,coll=(('jain:sutrakritanga','Sutrakritanga','Sūtrakṛtāṅga') if sec.startswith('book-') else ('jain:uttaradhyayana','Uttaradhyayana Sutra','Uttarādhyayana Sūtra'))
        ci+=1; bl=blocks(load(key,slug)); n=0
        for k,t in bl:
            if k!='p' or isnote(t) or len(t)<30: continue
            for c in verse_split(t): n+=1; add('Jainism','Dharmic',coll+' – '+src_coll,coll+' – '+sec.replace('-',' '),ci,n,c,ST,node,lab)
# ---------- Rig Veda (Griffith)
for slug in order('rigveda'):
    sec=slug.split('/')[-1]; m=re.match(r'rig-veda-book-(\d+)-hymn-([a-z]+)-?(.*)',sec)
    if not m: continue
    md=int(m.group(1)); bl=blocks(load('rigveda',slug))
    head=next((t for k,t in bl if k=='h'),sec)
    lines='\n'.join(t for k,t in bl if k=='p' and not isnote(t)).split('\n')
    verses=[]; 
    for l in lines:
        l=l.strip()
        if not l: continue
        mm=re.match(r'^(\d{1,2})\.?\s+(.*)',l)
        if mm: verses.append([int(mm.group(1)),mm.group(2)])
        elif verses: verses[-1][1]+=' '+l
    for vn,vt in verses:
        add('Hinduism','Dharmic','Rig Veda (Ralph T. H. Griffith 1896)',f'Rig Veda Mandala {md} – {head}',md,vn,vt,ST,f'rigveda:{(md+1)//2}',f'Rig Veda: Mandalas {(md+1)//2*2-1}–{(md+1)//2*2}')
# ---------- Zoroastrianism
GATHA={'yasna-xxviii','yasna-xxix','yasna-xxx','yasna-xxxi','yasna-xxxii','yasna-xxxiii','yasna-xxxiv','yasna-xliii','yasna-xliv','yasna-xlv','yasna-xlvi','yasna-xlvii','yasna-xlviii','yasna-xlix','yasna-l','yasna-li','yasna-liii'}
def zor(key,slug,node,lab,coll,ch,after_translation=False):
    bl=blocks(load(key,slug)); n=0; on=not after_translation
    head=next((t for k,t in bl if k=='h'),slug.split('/')[-1])
    for k,t in bl:
        if k!='p': continue
        if not on:
            if re.match(r'^Translation\.?$',t.strip()): on=True
            continue
        if isnote(t) or len(t)<25: continue
        for c in chunk(t): n+=1; add('Zoroastrianism','Iranian',coll,f'{coll.split(" (")[0]} – {head}',ch,n,c,ST,node,lab)
ci=0
for slug in order('avesta1'):
    sec=slug.split('/')[-1]
    if sec.startswith('fargard'): ci+=1; zor('avesta1',slug,'zor:vendidad','Avesta: Vendidad','Vendidad (James Darmesteter, SBE 4)',ci)
ci=0
for slug in order('avesta2'):
    sec=slug.split('/')[-1]
    if re.search(r'(preliminary|index|avesta-khorda)',sec): continue
    ci+=1
    if 'nyayis' in sec or sec.startswith('sirozah') or sec in ('yast-xii','yast-xii-38'): zor('avesta2',slug,'zor:khorda','Avesta: Khorda Avesta (Nyayis & Sirozah)','Khorda Avesta (James Darmesteter, SBE 23)',ci)
    else: zor('avesta2',slug,'zor:yashts','Avesta: Yashts','Yashts (James Darmesteter, SBE 23)',ci)
ci=0
for slug in order('avesta3'):
    sec=slug.split('/')[-1]
    if sec in GATHA: ci+=1; zor('avesta3',slug,'zor:gathas','Avesta: Gathas of Zarathushtra','Gathas (L. H. Mills, SBE 31)',ci,after_translation=True)
    elif sec.startswith('yasna-') or sec.startswith('visparad'): ci+=1; zor('avesta3',slug,'zor:yasna','Avesta: Yasna & Visperad liturgy','Yasna (L. H. Mills, SBE 31)',ci)
# ---------- Buddhism: Dhammapada + Sutta Nipata
DHP_LAST=[0]
ci=0
for slug in order('dhp'):
    sec=slug.split('/')[-1]; bl=blocks(load('dhp',slug))
    if sec.startswith('chapter-'):
        ci+=1
        for k,t in bl:
            if k!='p': continue
            m=re.match(r'^(\d{1,3})\.\s+(.*)',norm(t))
            if m and not t.startswith('[') and int(m.group(1))>DHP_LAST[0]: DHP_LAST[0]=int(m.group(1)); add('Buddhism','Dharmic','Dhammapada (F. Max Müller, SBE 10)',f'Dhammapada ch. {ci} – {sec[8:].replace("-"," ")}',ci,int(m.group(1)),m.group(2),ST,'bud:dhammapada','Dhammapada')
    elif re.match(r'^(i|ii|iii|iv|v)-[a-z]+vagga$',sec):
        n=0; vg=sec.split('-')[1]
        for k,t in bl:
            if k!='p' or isnote(t) or len(t)<30: continue
            for c in verse_split(t): n+=1; add('Buddhism','Dharmic','Sutta Nipata (V. Fausbøll, SBE 10)',f'Sutta Nipata – {vg.capitalize()}',sec.split('-')[0].upper(),n,c,ST,'bud:suttanipata','Sutta Nipata')
# ---------- Mahayana
for slug in order('mahayana'):
    sec=slug.split('/')[-1]
    if sec.startswith('book-'): node,lab,coll='bud:buddhacarita','Buddhacarita (Life of the Buddha)','Buddhacarita of Asvaghosha (E. B. Cowell, SBE 49)'
    elif 'vagrakkhedika' in sec: node,lab,coll='bud:diamond','Diamond Sutra','Diamond Sutra – Vajracchedika (F. Max Müller, SBE 49)'
    elif 'hridaya' in sec: node,lab,coll='bud:heart','Heart Sutra','Heart Sutra – Prajnaparamita Hridaya (F. Max Müller, SBE 49)'
    elif 'sukhavati' in sec or 'amitayur' in sec: node,lab,coll='bud:pureland','Pure Land Sutras (Sukhavati & Amitayur)','Pure Land Sutras (Müller & Takakusu, SBE 49)'
    else: continue
    bl=blocks(load('mahayana',slug)); n=0
    for k,t in bl:
        if k!='p' or isnote(t) or len(t)<25: continue
        for c in chunk(t): n+=1; add('Buddhism','Dharmic',coll,f'{lab} – {sec.replace("-"," ")}',sec.split('-')[-1] if sec.startswith('book-') else 1,n,c,ST,node,lab)
# ---------- Confucian: Mean, Great Learning, Mencius
for key,slugsel,node,lab,coll in (('mean',None,'conf:mean','Doctrine of the Mean','Doctrine of the Mean (James Legge 1893)'),('learning',None,'conf:learning','The Great Learning','The Great Learning (James Legge 1893)'),('mencius',None,'conf:mencius','Mencius','Mencius (James Legge)')):
    ci=0
    for slug in order(key):
        ci+=1; bl=blocks(load(key,slug)); n=0
        for k,t in bl:
            if k!='p' or isnote(t) or len(t)<30 or re.search(r'translated by|^\d+ BC$',t): continue
            for c in chunk(t): n+=1; add('Confucianism','East Asian',coll,lab if key!='mencius' else f'Mencius – part {ci}',ci,n,c,ST,node,lab)
# ---------- Taoism: Zhuangzi + Thai Shang
for key in ('tao1','tao2'):
    for slug in order(key):
        sec=slug.split('/')[-1]
        m=re.match(r'^book-([ivxl]+)-',sec)
        if m:
            bn=roman(m.group(1).upper()) if True else 0
            node,lab=(('tao:zhuangzi-inner','Zhuangzi: Inner Chapters (1–7)') if bn<=7 else ('tao:zhuangzi-outer','Zhuangzi: Outer Chapters (8–22)') if bn<=22 else ('tao:zhuangzi-misc','Zhuangzi: Miscellaneous Chapters (23–33)'))
            coll='Zhuangzi / Kwang-ze (James Legge, SBE 39–40)'
        elif 'thai-shang' in sec: bn=1; node,lab,coll='tao:taishang','Treatise on Response & Retribution (Tai Shang)','Thai-Shang Tractate of Actions and their Retributions (Legge, SBE 40)'
        else: continue
        bl=blocks(load(key,slug)); n=0
        for k,t in bl:
            if k!='p' or isnote(t) or len(t)<30: continue
            for c in chunk(t): n+=1; add('Taoism','East Asian',coll,f'{coll.split(" (")[0]} – {sec.replace("-"," ")}',bn,n,c,ST,node,lab)
# ---------- Upanishads (Müller)
UPN=[('khandogya','Chandogya Upanishad'),('talavakara','Kena (Talavakara) Upanishad'),('kena','Kena (Talavakara) Upanishad'),('aitareya','Aitareya Aranyaka / Upanishad'),('kaushitaki','Kaushitaki Upanishad'),('vagasaneyi','Isha (Vajasaneyi) Upanishad'),('katha','Katha Upanishad'),('mundaka','Mundaka Upanishad'),('taittiri','Taittiriya Upanishad'),('brihad','Brihadaranyaka Upanishad'),('svetasvatara','Svetasvatara Upanishad'),('prasna','Prasna Upanishad'),('maitr','Maitrayana Upanishad')]
def upname(h):
    import unicodedata
    hh=re.sub(r'[^a-z]','',unicodedata.normalize('NFKD',h).encode('ascii','ignore').decode().lower())
    if 'talavakara' in hh: return 'Kena (Talavakara) Upanishad'
    for k,v in UPN:
        if k in hh and 'upanishad' in hh or (k in ('aitareya',) and k in hh and 'arany' in hh): return v
    return None
for key in ('upa1','upa2'):
    cur=None; started=False
    for slug in order(key):
        sec=slug.split('/')[-1]
        if re.match(r'^[ivx]+-(the-)?[a-z]+.*upanishad|^[ivx]+-the-aitareya-aranyaka|preface|program|translit|sanskrit|rammohun|position-of|different-classes|critical|meaning-of|works-on|first-translation|introduction|contents|page-index|start-reading|index|errata|hume',sec): continue
        bl=blocks(load(key,slug))
        for k,t in bl:
            if k=='h':
                u=upname(t)
                if u: cur=u
        if not cur: continue
        n=0; buf=None; items=[]
        for k,t in bl:
            if k!='p' or isnote(t): continue
            if re.match(r'^\d{1,3}\.\s',t) or buf is None:
                if buf: items.append(buf)
                buf=t
            else: buf+=' '+t
        if buf: items.append(buf)
        for it in items:
            for c in chunk(it): n+=1; add('Hinduism','Dharmic','The Upanishads (F. Max Müller, SBE 1 & 15)',f'{cur} – {sec}',sec,n,c,ST,'upa:'+re.sub(r'[^a-z]','',cur.lower().split()[0]),cur)
# ---------- Egyptian Book of the Dead (Budge)
for slug in order('bod'):
    sec=slug.split('/')[-1]
    if not sec.startswith('plate'): continue
    bl=blocks(load('bod',slug)); n=0
    for k,t in bl:
        if k!='p' or isnote(t) or len(t)<30 or t.startswith('Vignette') or re.match(r'^\d+\.\s',t) and len(t)<200 and '(' in t[:40]: continue
        for c in chunk(t): n+=1; add('Ancient Egyptian Religion','Ancient & Indigenous','Book of the Dead – Papyrus of Ani (E. A. Wallis Budge 1895)',f'Book of the Dead – {sec.replace("-"," ").title()}',sec,n,c,ST,'egypt:bod','Egyptian Book of the Dead')
# ---------- Norse Poetic Edda (Bellows)
heroic=False
for slug in order('edda'):
    sec=slug.split('/')[-1]
    if sec in ('general-introduction','pronouncing-index-of-proper-names'): continue
    if sec=='volundarkvitha': heroic=True
    node,lab=('norse:heroic','Poetic Edda: Heroic Poems') if heroic else ('norse:myth','Poetic Edda: Mythological Poems')
    bl=blocks(load('edda',slug)); n=0
    for k,t in bl:
        if k!='p': continue
        m=re.match(r'^(\d{1,3})\.\s+(.*)',t,re.S)
        if m and not t.startswith('['): add('Norse Religion','Ancient & Indigenous','The Poetic Edda (Henry Adams Bellows 1923)',f'Poetic Edda – {sec.replace("-"," ").title()}',sec,int(m.group(1)),m.group(2),ST,node,lab)
json.dump(P,open(ROOT+'/work/p_all.json','w'))
print(len(P)); c=Counter(p['node_label'] for p in P[58172:]); 
for k,v in sorted(c.items(),key=lambda x:-x[1]): print(v,k)
print('nodes',len(set(p['node'] for p in P)))
