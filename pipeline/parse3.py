import json,re,os,html,sys
from collections import Counter
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
src=open(ROOT+'/pipeline/parse2.py').read()
head=src[:src.find('# ---------- Sikh')]
exec(head.replace("P=json.load(open(ROOT+'/work/p_part1.json'))","P=json.load(open(ROOT+'/work/p_all.json')); N0=len(P)"))
GR=ROOT+'/raw/'
def gut(n):
    s=open(f'{GR}pg{n}.txt',encoding='utf-8').read().replace('\r','')
    a=s.find('*** START'); a=s.find('\n',a); z=s.find('*** END'); return s[a:z]
AI='Ancient & Indigenous'; ESO='Esoteric, Gnostic & Mystery'
def simple(key,rel,fam,coll,node,lab,slugok=lambda s:True,maxlen=700,booklab=None,src=ST,filt=None):
    ci=0
    for slug in order(key):
        sec=slug.split('/')[-1]
        if not slugok(sec): continue
        ci+=1; bl=blocks(load(key,slug)); n=0
        head=next((t for k,t in bl if k=='h'),sec.replace('-',' '))
        nd,lb=(node(sec,ci),lab(sec,ci)) if callable(node) else (node,lab)
        for k,t in bl:
            if k!='p' or isnote(t) or len(t)<25: continue
            if filt and not filt(t): continue
            t=re.sub(r'<[^>]*- ?JMG>','',html.unescape(t))
            for c in chunk(t,maxlen): n+=1; add(rel,fam,coll,(booklab or coll.split(' (')[0])+' – '+head[:80],ci,n,c,src,nd,lb)
# ---- Pyramid Texts: one passage per Utterance
for ci,slug in enumerate(order('pyt')):
    sec=slug.split('/')[-1]
    if not re.match(r'^\d+-',sec): continue
    bl=blocks(load('pyt',slug)); cur=None; buf=[]
    def flush():
        if cur and buf:
            txt=re.sub(r'(^|\s)\d{1,4}[a-z]\.\s',' ',' '.join(buf))
            for c in chunk(txt,800): add('Ancient Egyptian Religion',AI,'Pyramid Texts (Samuel A. B. Mercer 1952)',f'Pyramid Texts – {sec.split("-",1)[1].replace("-"," ")[:70]}',ci+1,cur,c,ST,'egypt:pyramid','Pyramid Texts (Old Kingdom)')
    for k,t in bl:
        m=re.match(r'^Utterance (\d+[A-Z]?)',t.strip())
        if m: flush(); cur=m.group(1); buf=[]; continue
        if k=='p' and cur and not isnote(t): buf.append(t)
    flush()
# ---- Mesopotamian
simple('enuma','Mesopotamian Religion',AI,'Enuma Elish (L. W. King 1902)','meso:enuma','Enuma Elish (Babylonian Creation)',filt=lambda t:'Translator' not in t and 'etext' not in t,maxlen=600)
simple('ishtar','Mesopotamian Religion',AI,'Descent of Ishtar into the Lower World (M. Jastrow 1915)','meso:ishtar','Descent of Ishtar',filt=lambda t:'Civilization of Babylonia' not in t,maxlen=600)
simple('gilg','Mesopotamian Religion',AI,'Epic of Gilgamish (R. Campbell Thompson 1928)','meso:gilgamesh','Epic of Gilgamesh',slugok=lambda s:'tablet' in s,maxlen=600)
# ---- Greek
def ll_split(text):
    return [x.strip() for x in re.split(r'\(ll?\.\s*[\d\-–]+\)',text) if len(x.strip())>20]
bl=blocks(load('theogony',order('theogony')[0])); n=0
for c in ll_split(' '.join(t for k,t in bl if k=='p' and 'translated by' not in t)):
    for cc in chunk(c): n+=1; add('Ancient Greek Religion',AI,'Theogony of Hesiod (H. G. Evelyn-White 1914)','Hesiod – Theogony',1,n,cc,ST,'greek:hesiod','Hesiod: Theogony & Works and Days')
g=gut(348)
wd=g.find('WORKS AND DAYS',g.find('THE HOMERIC HYMNS')+20 if False else 0)
# works and days body
i1=[m.start() for m in re.finditer(r'\nWORKS AND DAYS\n',g)]
i2=g.find('\nTHE DIVINATION BY BIRDS')
if i1:
    body=g[i1[-1]:i2 if i2>i1[-1] else i1[-1]+120000]
    n=0
    for c in ll_split(body):
        for cc in chunk(c): n+=1; add('Ancient Greek Religion',AI,'Works and Days (H. G. Evelyn-White 1914)','Hesiod – Works and Days',2,n,cc,'Project Gutenberg #348','greek:hesiod','Hesiod: Theogony & Works and Days')
hh=g[[m.start() for m in re.finditer(r'\nTHE HOMERIC HYMNS\n',g)][-1]:g.find('\nHOMERICA\n',g.find('XXXIII. TO THE DIOSCURI'))]
for m in re.finditer(r'\n([IVXL]+)\. (TO [^\n]+)\n(.*?)(?=\n[IVXL]+\. TO |\Z)',hh,re.S):
    name=re.sub(r'\s*\d+$','',m.group(2)).title(); n=0
    for c in ll_split(m.group(3)):
        c=re.sub(r'\[\d+\]','',c)
        for cc in chunk(c): n+=1; add('Ancient Greek Religion',AI,'Homeric Hymns (H. G. Evelyn-White 1914)',f'Homeric Hymn {m.group(1)} – {name}',roman(m.group(1)),n,cc,'Project Gutenberg #348','greek:homeric','Homeric Hymns')
simple('orphic','Ancient Greek Religion',AI,'Orphic Hymns (Thomas Taylor 1792)','greek:orphic','Orphic Hymns',slugok=lambda s:not s.startswith('section-'),maxlen=700)
# ---- Gnostic
th=load('thomas',order('thomas')[0]); tt=html.unescape(re.sub(r'<[^>]+>','\n',re.sub(r'<br\s*/?>','\n',th)))
i0=tt.find('II: Coptic Gospel of Thomas'); i1=tt.find('III:',i0)
body=norm(tt[i0+len('II: Coptic Gospel of Thomas'):i1])
parts=re.split(r'(?:^|\s)(\d{1,3}[ab]?|P)\)\s',body)
seen=0
for i in range(1,len(parts)-1,2):
    lab=parts[i]; txt=parts[i+1]
    if lab=='P': add('Gnosticism',ESO,'Gospel of Thomas (T. O. Lambdin tr., via sacred-texts)','Gospel of Thomas – Prologue',0,0,txt,ST,'gnostic:thomas','Gospel of Thomas'); continue
    nn=int(re.match(r'\d+',lab).group(0))
    if nn==seen+1 or (nn==seen and lab[-1] in 'ab'):
        seen=nn; add('Gnosticism',ESO,'Gospel of Thomas (T. O. Lambdin tr., via sacred-texts)',f'Gospel of Thomas – Saying {nn}',1,lab,txt,ST,'gnostic:thomas','Gospel of Thomas')
    elif P[-1]['node']=='gnostic:thomas': P[-1]['text']+=' '+lab+') '+norm(txt)
if True:
    print('thomas sayings',seen)
simple('pistis','Gnosticism',ESO,'Pistis Sophia (G. R. S. Mead 1921)','gnostic:pistis','Pistis Sophia',slugok=lambda s:s.startswith('chapter-'))
simple('mandaean','Mandaeism',ESO,'Mandaean John-Book extracts (G. R. S. Mead 1924)','mandaean:john','Mandaean John-Book (Drashe d-Yahya)',slugok=lambda s:s in ('ii-the-story-of-the-breach-with-judaism','iii-some-typical-extracts'))
simple('herm','Hermeticism',ESO,'Corpus Hermeticum (G. R. S. Mead 1906)','hermetic:corpus','Corpus Hermeticum (Hermes Trismegistus)',slugok=lambda s:not s.startswith('an-introduction'))
# ---- Second Temple pseudepigrapha
simple('enoch','Second Temple Judaism',"Abrahamic",'1 Enoch (R. H. Charles 1917)','apoc:enoch','Book of Enoch (1 Enoch)',slugok=lambda s:s.startswith('chapter-'),filt=lambda t:not re.match(r'^CHAPTER',t))
ok=[False]
def jub(s):
    if s=='prologue': ok[0]=True
    return ok[0]
simple('jubilees','Second Temple Judaism','Abrahamic','Book of Jubilees (R. H. Charles 1917)','apoc:jubilees','Book of Jubilees',slugok=jub)
# ---- Celtic, Finnic, Hawaiian, Ethiopian
simple('mab','Celtic Religion & Myth',AI,'The Mabinogion (Lady Charlotte Guest 1877)','celtic:mabinogion','Mabinogion (Welsh)',slugok=lambda s:not re.search(r'dedication|preface|versions|notice|llyn-dulyn',s))
simple('kalevala','Finnic Religion & Myth',AI,'Kalevala (John Martin Crawford 1888)','finnic:kalevala','Kalevala (Finnish epic)',slugok=lambda s:s.startswith('rune-') or s in ('proem','epilogue'),maxlen=600)
simple('kumulipo','Hawaiian Religion',AI,'The Kumulipo (Queen Liliuokalani 1897)','hawaii:kumulipo','Kumulipo (Hawaiian Creation Chant)',slugok=lambda s:'genealogy' not in s,maxlen=600)
simple('kebra','Ethiopian Orthodox Christianity','Abrahamic','Kebra Nagast (E. A. Wallis Budge 1922)','ethiopia:kebra','Kebra Nagast (Glory of Kings)',slugok=lambda s:bool(re.match(r'^\d+-',s)))
# ---- Neoplatonism: Enneads
en=[0]
def enn(s):
    m=re.match(r'^the-(first|second|third|fourth|fifth|sixth)-ennead',s)
    if m: en[0]=['first','second','third','fourth','fifth','sixth'].index(m.group(1))+1
    return s.startswith('section-') and en[0]>0
simple('enneads','Neoplatonism',ESO,'Enneads of Plotinus (Stephen MacKenna 1917–30)','neo:enneads','Plotinus: Enneads',slugok=enn,booklab='Enneads')
# ---- Prose Edda (Gylfaginning)
g=gut(18947); a=g.find('THE FOOLING OF GYLFE.'); a=g.find('THE FOOLING OF GYLFE.',a+10); z=g.find('BRAGARŒDUR') if 'BRAGARŒDUR' in g else g.find('BRAGE',a+1000)
body=g[a:z if z>a else a+150000]; ch=0
for seg in re.split(r'\nCHAPTER ([IVXL]+)\.\n',body)[1:]:
    if re.fullmatch(r'[IVXL]+',seg):
        nc=roman(seg)
        if nc<ch: break
        ch=nc; continue
    n=0
    for para in re.split(r'\n\s*\n',seg):
        para=norm(para)
        if len(para)<30 or para.isupper() or para.startswith('[Footnote'): continue
        for c in chunk(para): n+=1; add('Norse Religion',AI,'Prose Edda – Gylfaginning (R. B. Anderson 1880)',f'Prose Edda – Gylfaginning ch. {ch}',ch,n,c,'Project Gutenberg #18947','norse:prose','Prose Edda: Gylfaginning')
# ---- Popol Vuh (Spence 1908)
g=gut(56550); a=g.find('THE FIRST BOOK'); z=g.find('\nNOTES') if '\nNOTES' in g else len(g)
bk=0
for para in re.split(r'\n\s*\n',g[a:]):
    p2=norm(para)
    m=re.match(r'^THE (FIRST|SECOND|THIRD|FOURTH) BOOK$',p2)
    if m: bk=['FIRST','SECOND','THIRD','FOURTH'].index(m.group(1))+1; n=0; continue
    if p2.isupper() or len(p2)<40: continue
    if re.match(r'^(BIBLIOGRAPHY|NOTES|INDEX)',p2): break
    if bk:
        for c in chunk(p2): n+=1; add('Maya Religion',AI,'Popol Vuh (Lewis Spence 1908 summary & extracts)',f'Popol Vuh – Book {bk}',bk,n,c,'Project Gutenberg #56550','maya:popol','Popol Vuh (K’iche’ Maya)')
# ---- Book of Mormon
g=gut(17); cur=None
for m in re.finditer(r'\n(\d? ?[A-Z][a-z]+(?: of [A-Z][a-z]+)?) Chapter (\d+)\n|\n(\d+):(\d+) (.*?)(?=\n\s*\n|\n\d+:\d+ |\n\d? ?[A-Z][a-z]+(?: of [A-Z][a-z]+)? Chapter \d+\n)',g,re.S):
    if m.group(1): cur=m.group(1); continue
    if not cur: continue
    bk=cur.split()[-1] if cur[0].isdigit() else cur
    node=('lds:early','Book of Mormon: 1 Nephi–Words of Mormon') if bk in ('Nephi','Jacob','Enos','Jarom','Omni','Mormon') and not cur.startswith('3') and not cur.startswith('4') and cur!='Mormon' else None
    if cur in ('Mosiah','Alma'): node=('lds:mosiah-alma','Book of Mormon: Mosiah–Alma')
    if node is None: node=('lds:late','Book of Mormon: Helaman–Moroni')
    if cur=='Words of Mormon': node=('lds:early','Book of Mormon: 1 Nephi–Words of Mormon')
    add('Latter-day Saints','Abrahamic','Book of Mormon (1830; Project Gutenberg)',cur,m.group(3),m.group(4),m.group(5),'Project Gutenberg #17',node[0],node[1])
json.dump(P,open(ROOT+'/work/p_final.json','w'))
c=Counter(p['node_label'] for p in P[N0:])
for k,v in sorted(c.items(),key=lambda x:-x[1]): print(v,k)
print('TOTAL',len(P),'nodes',len(set(p['node'] for p in P)),'religions',len(set(p['religion'] for p in P)))
