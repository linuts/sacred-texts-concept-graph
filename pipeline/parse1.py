# Parse raw sources into passages.jsonl
import json,re,os,html,glob,unicodedata
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
RAW=ROOT+'/raw'
OUT=ROOT+'/work'; os.makedirs(OUT,exist_ok=True)
P=[]
def norm(t):
    t=html.unescape(t); t=t.replace('\u00a0',' ')
    t=re.sub(r'\s+',' ',t).strip(); return t
def add(rel,fam,coll,book,ch,vs,text,src,node,node_label=None):
    text=norm(text)
    if len(text)<3: return
    P.append(dict(religion=rel,tradition_family=fam,collection=coll,book=book,chapter=str(ch),verse=str(vs),text=text,source=src,node=node,node_label=node_label or node))
# ---------- Bible KJV
b=json.load(open(RAW+'/bible_kjv.json',encoding='utf-8-sig'))
for bi,bk in enumerate(b):
    testament='Old Testament' if bi<39 else 'New Testament'
    for ci,ch in enumerate(bk['chapters']):
        for vi,v in enumerate(ch):
            v=re.sub(r'\{[^}]*\}','',v)  # KJV italic/notes braces
            add('Christianity','Abrahamic',f'Holy Bible (KJV) – {testament}',bk['name'],ci+1,vi+1,v,'KJV 1769 via github.com/thiagobodruk/bible','bible:'+bk['name'],bk['name'])
# ---------- Quran (Pickthall)
q=json.load(open(RAW+'/quran_pickthall.json'))['quran']; qi={c['chapter']:c for c in json.load(open(RAW+'/quran_info.json'))['chapters']}
QG=[(1,2),(3,4),(5,6),(7,9),(10,16),(17,22),(23,33),(34,45),(46,66),(67,114)]
def qgroup(c):
    for a,z in QG:
        if a<=c<=z: return f'quran:{a}-{z}', f'Quran: Surahs {a}–{z} ({qi[a]["name"]}–{qi[z]["name"]})'
for v in q:
    c=v['chapter']; nid,lab=qgroup(c)
    add('Islam','Abrahamic','The Holy Quran (Pickthall 1930)',f'Surah {c}: {qi[c]["name"]} ({qi[c]["englishname"]})',c,v['verse'],v['text'],'Pickthall translation via fawazahmed0/quran-api (jsDelivr)',nid,lab)
# ---------- Hadith
def hadith(fn,coll,short,groups):
    h=json.load(open(RAW+'/'+fn)); sec=h['metadata']['sections']
    for x in h['hadiths']:
        bk=x['reference']['book']; t=x['text'].strip()
        if not t: continue
        if groups:
            g=[gg for gg in groups if gg[0]<=bk<=gg[1]]
            a,z=(g[0][0],g[0][1]) if g else (bk,bk)
            nid=f'{short}:{a}-{z}'; lab=f'{coll}: Books {a}–{z} ({sec.get(str(a),"")[:28]}…)'
        else: nid=short; lab=coll
        add('Islam','Abrahamic',coll+' (Hadith)',f'{coll} – Book {bk}: {sec.get(str(bk),"")}',bk,x['hadithnumber'],t,'fawazahmed0/hadith-api (jsDelivr)',nid,lab)
hadith('hadith_bukhari.json','Sahih al-Bukhari','bukhari',[(1,8),(9,22),(23,33),(34,52),(53,63),(64,65),(66,80),(81,97)])
hadith('hadith_muslim.json','Sahih Muslim','muslim',[(1,4),(5,15),(16,25),(26,40),(41,56)])
hadith('hadith_nawawi.json','Forty Hadith of an-Nawawi','nawawi',None)
hadith('hadith_qudsi.json','Forty Hadith Qudsi','qudsi',None)
# ---------- Mishnah (Sefaria)
for f in sorted(glob.glob(RAW+'/mishnah/*.json')):
    if f.endswith('_list.json'): continue
    m=json.load(open(f)); title=m['title']; seder=m['categories'][1]
    if title=='Pirkei Avot': nid,lab='mishnah:avot','Mishnah: Pirkei Avot (Ethics of the Fathers)'
    else: nid,lab='mishnah:'+seder.split()[-1].lower(), f'Mishnah: {seder}'
    for ci,ch in enumerate(m['text']):
        for vi,v in enumerate(ch):
            if isinstance(v,list): v=' '.join(v)
            v=re.sub(r'<[^>]+>','',v or '')
            add('Judaism','Abrahamic','Mishnah (Sefaria – Mishnah Yomit, Joshua Kulp)',title,ci+1,vi+1,v,'Sefaria-Export (storage.googleapis.com/sefaria-export), CC-BY',nid,lab)
# ---------- Gita
tr=json.load(open(RAW+'/gita_translation.json')); vs={v['id']:v for v in json.load(open(RAW+'/gita_verse.json'))}
for t in tr:
    if t['authorName']!='Swami Sivananda' or t['lang']!='english': continue
    v=vs[t['verse_id']]; c=v['chapter_number']
    nid='gita'
    txt=re.sub(r'^\s*\d+\.\d+\s*','',t['description'])
    add('Hinduism','Dharmic','Bhagavad Gita (Swami Sivananda)',f'Bhagavad Gita ch. {c}',c,v['verse_number'],txt,'github.com/gita/gita (jsDelivr)',nid,'Bhagavad Gita')
# ---------- Gutenberg helpers
def gut(n):
    s=open(f'{RAW}/pg{n}.txt',encoding='utf-8').read().replace('\r','')
    a=s.find('*** START'); a=s.find('\n',a); z=s.find('*** END'); return s[a:z]
# Tao Te Ching (Legge, pg216): chapters separated by blank-line runs, header "N. "
s=gut(216); s='\n\n\n'+s[s.find('Ch. 1. 1.'):]
cur=0; chs={}
for mm in re.finditer(r'(\n\s*\n)([^\n].*?)(?=\n\s*\n|\Z)',s,re.S):
    gap=mm.group(1).count('\n'); b2=mm.group(2).strip()
    m=re.match(r'^(?:Ch\. )?(\d{1,2})\.(?:\s+|$)(1\. )?',b2)
    if m and int(m.group(1))==cur+1 and (m.group(2) or gap>=3 or b2.startswith('Ch.')):
        cur+=1; chs[cur]=[b2[m.end():]]
    elif cur: chs[cur].append(b2)
if not chs.get(1): chs[1]=[s[len('Ch. 1. 1.'):s.find('\n2. ')]]
for n in sorted(chs):
    add('Taoism','East Asian','Tao Te Ching (James Legge 1891)','Tao Te Ching',n,1,re.sub(r'(?m)^\s*\d\.\s*','',' '.join(chs[n])) if False else ' '.join(chs[n]),'Project Gutenberg #216','tao:ttc','Tao Te Ching (Laozi)')
# Analects + Great Learning + Doctrine of the Mean (pg3330)
s=gut(3330)
ia=s.find('CONFUCIAN ANALECTS.\n'); ig=len(s)
def chaps(block,coll,bookname,nidf,labf):
    bk=0; 
    for seg in re.split(r'\n(?=BOOK [IVXL]+\.|\s+CHAP(?:TER|\.)\s+[IVXL]+\.)',block):
        mb=re.match(r'BOOK ([IVXL]+)\.',seg)
        if mb: bk+=1; continue
        mc=re.match(r'\s+CHAP(?:TER|\.)\s+([IVXL]+)\.\s*',seg)
        if not mc: continue
        txt=seg[mc.end():]
        txt=re.split(r'\n\s*\n\s*\n',txt)[0]
        add('Confucianism','East Asian',coll,bookname(bk),max(bk,1),roman(mc.group(1)),txt,'Project Gutenberg #3330 (Legge)',nidf(bk),labf(bk))
def roman(r):
    v={'I':1,'V':5,'X':10,'L':50,'C':100}; t=0
    for i,c in enumerate(r):
        t+= -v[c] if i+1<len(r) and v[r[i+1]]>v[c] else v[c]
    return t
chaps(s[ia:ig],'Confucian Analects (Legge)',lambda b:f'Analects Book {b}',lambda b:'conf:analects1' if b<=10 else 'conf:analects2',lambda b:'Analects: Books 1–10' if b<=10 else 'Analects: Books 11–20')
# Hidden Words (pg16941): body after contents
s=gut(16941)
for part,pat in (('Part I – From the Arabic','From the Arabic'),('Part II – From the Persian','From the Persian')):
    pass
body=s[s.find('IN THE NAME OF THE LORD OF UTTERANCE'):] if 'IN THE NAME OF THE LORD OF UTTERANCE' in s else s
cut=[m.start() for m in re.finditer(r'(?i)part ii',body)]
persian_start=body.find('IN THE NAME OF THE LORD OF UTTERANCE',100)
for m in re.finditer(r'\n\s*(\d{1,2})\s*\n(.*?)(?=\n\s*\d{1,2}\s*\n|\Z)',body,re.S):
    pass
# simpler: blocks starting with "O SON OF" / "O ..." paragraphs
paras=[norm(x) for x in re.split(r'\n\s*\n',body) if norm(x)]
part='From the Arabic'; num=0
for x in paras:
    if 'Persian' in x and len(x)<80: part='From the Persian'; num=0; continue
    if re.match(r'^(O |O\s)',x) and len(x)>40:
        num+=1; add("Bahá'í",'Abrahamic',"The Hidden Words of Bahá'u'lláh (Shoghi Effendi tr.)",f'Hidden Words – {part}',1 if part.endswith('Arabic') else 2,num,x,'Project Gutenberg #16941','bahai:hidden',"The Hidden Words (Bahá'u'lláh)")
# Yoga Sutras (Johnston, pg2526): sutra paragraphs "N. ..." (book headings)
s=gut(2526); s=s[s.find('INTRODUCTION TO BOOK I',s.find('INTRODUCTION TO BOOK I')+10):]
bk=0
for x in re.split(r'\n\s*\n',s):
    xx=norm(x)
    m=re.match(r'^BOOK (I{1,3}|IV)$',xx)
    if m: bk=roman(m.group(1)); continue
    m=re.match(r'^(\d{1,2})\. (.+)$',xx)
    if m and bk and len(xx)<400:
        add('Hinduism','Dharmic','Yoga Sutras of Patanjali (Charles Johnston 1912)',f'Yoga Sutras Book {bk}',bk,int(m.group(1)),m.group(2),'Project Gutenberg #2526','hindu:yoga','Yoga Sutras of Patanjali')
json.dump(P,open(OUT+'/p_part1.json','w'))
from collections import Counter
print(len(P)); print(Counter(p['collection'] for p in P)); print(len(set(p['node'] for p in P)))
