import re,html,json,os,glob
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
W=ROOT+'/'; R=W+'raw/st/'
ST='sacred-texts.com (Internet Sacred Text Archive)'
FAM='Strange & Fringe'
OUT=[]
def txt(s):
    s=re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>','',s)
    s=re.sub(r'(?i)<br\s*/?>','\n',s); s=re.sub(r'(?i)</(p|h\d|div|li|blockquote|tr)>','\n\n',s)
    s=re.sub(r'<[^>]+>','',s); return html.unescape(s).replace('\xa0',' ')
def norm(t): return re.sub(r'\s+',' ',t).strip()
def pages(key):
    order=json.load(open(R+key+'/_order.json'))
    for l in order:
        f=R+key+'/'+l.replace('/','__')+'.html'
        if os.path.exists(f): yield l.split('/')[-1],txt(open(f).read())
def paras(t,minlen=40):
    out=[]
    for p in re.split(r'\n\s*\n',t):
        p=norm(p)
        if len(p)<minlen: continue
        if sum(c.isalpha() for c in p)<0.6*len(p): continue
        out.append(p)
    return out
def add(rel,coll,book,ch,vs,text,src,node,label):
    text=norm(text)
    if len(text)<3: return
    OUT.append(dict(religion=rel,tradition_family=FAM,collection=coll,book=book,chapter=str(ch),verse=str(vs),text=text,source=src,node=node,node_label=label))
def roman(s):
    v={'I':1,'V':5,'X':10,'L':50,'C':100}; s=s.upper(); t=0
    for i,c in enumerate(s):
        n=v.get(c,0); t+= -n if i+1<len(s) and v.get(s[i+1],0)>n else n
    return t
# --- Thelema: Liber AL
for slug,t in pages('liberal'):
    t=re.split(r'(?i)the comment\.',t)[0]
    parts=re.split(r'\n\s*Chapter (I{1,3})\s*\n',t)
    for k in range(1,len(parts),2):
        ch=roman(parts[k]); body='\n'+parts[k+1]
        vs=re.split(r'\n\s*(\d{1,2})\.\s*',body)
        for j in range(1,len(vs),2):
            add('Thelema','The Book of the Law (Liber AL vel Legis, 1904)','Liber AL',ch,vs[j],vs[j+1],ST,'thelema:al','Thelema: The Book of the Law')
# --- Discordianism
for slug,t in pages('discordia'):
    i=t.find('-Robert Anton Wilson'); t=t[i:] if i>=0 else t
    t=t.split('\n',1)[1]
    n=0
    for p in paras(t,25):
        if re.search(r'Loompanics|mpython@|Transcribed to',p): continue
        p=p.strip('~ ').strip()
        if len(p)<25: continue
        n+=1; add('Discordianism','Principia Discordia (Malaclypse the Younger, 1965/1970; Kopyleft)','Principia Discordia','',n,p,ST,'discordia','Principia Discordia')
# --- Heaven's Gate
n=0; ch=0
for slug,t in pages('hgate'):
    ch+=1; title=slug.replace('how-and-when-heaven-s-gate-may-be-entered-','').replace('-',' ').strip().title() or 'Introduction'
    k=0
    for p in paras(t,40):
        if re.search(r'sacred-texts|Next:|Previous:|Copyright|@|http|www\.|\(\d{3}\)',p): continue
        k+=1; add("Heaven's Gate","How and When 'Heaven's Gate' May Be Entered (1996; heavensgate.com)",title[:60],ch,k,p,ST+"; original at heavensgate.com",'hgate',"Heaven's Gate: How and When Heaven's Gate May Be Entered")
# --- Theosophy: Stanzas of Dzyan
for slug,t in pages('dzyan'):
    t=re.sub(r'\[\[[^\]]*\]\][^\n]*','',t)
    parts=re.split(r'STANZA ([IVX]+)\.',t)
    for k in range(1,len(parts),2):
        ch=roman(parts[k]); body='\n'+parts[k+1].split('[[Footnote')[0]
        vs=re.split(r'\n\s*(\d{1,2})\.\s*',body)
        for j in range(1,len(vs),2):
            v=norm(vs[j+1]).strip(' .-')
            if len(v)>10: add('Theosophy','The Secret Doctrine: Stanzas of Dzyan (Blavatsky, 1888)','Stanzas of Dzyan',ch,vs[j],v,ST,'theosophy:dzyan','Theosophy: Stanzas of Dzyan')
# --- Aradia
ch=0
for slug,t in pages('aradia'):
    if not slug.startswith('chapter-'): continue
    ch+=1; k=0
    for p in paras(t,40):
        if re.match(r'(?i)chapter [ivx]+$',p) or re.match(r'\d+:\d+',p): continue
        if len(re.findall(r'\b(the|and|of|to)\b',p,re.I))<2: continue
        k+=1; add('Italian Witchcraft (Stregheria)','Aradia, or the Gospel of the Witches (C. G. Leland, 1899)','Aradia',ch,k,p,ST,'aradia','Aradia: Gospel of the Witches')
# --- Swedenborg: Heaven and Hell (numbered sections)
for slug,t in pages('swed'):
    t=t.split('Footnotes')[0]
    vs=re.split(r'\n\s*(\d{1,3})\.\s+',t)
    for j in range(1,len(vs),2):
        body=vs[j+1]
        body=re.split(r'\n\s*\[?\d+\]?\s*(?:Arcana|AC|See)',body)[0]; body=re.sub(r'\s\d+-\d+\b','',body)
        add('Swedenborgianism (New Church)','Heaven and Hell (Swedenborg, 1758; tr. Ager)','Heaven and Hell','',vs[j],body,ST,'swedenborg:hh','Swedenborg: Heaven and Hell')
# --- Christian Science
ch=0
for slug,t in pages('csci'):
    if not slug.startswith('chapter-'): continue
    ch+=1; title=re.sub(r'^chapter-[ivx]+-','',slug).replace('-',' ').title(); k=0
    t=re.sub(r'\n\s*p\. \d+\s*\n','\n',t)
    for p in paras(t,60):
        if re.match(r'(?i)chapter [ivx]+',p): continue
        k+=1; add('Christian Science','Science and Health with Key to the Scriptures (Mary Baker Eddy, 1875/1910)',title,ch,k,p,ST,'csci','Christian Science: Science and Health')
# --- Kybalion
ch=0
for slug,t in pages('kyb'):
    if not slug.startswith('chapter-'): continue
    ch+=1; title=re.sub(r'^chapter-[ivx]+-','',slug).replace('-',' ').title(); k=0
    for p in paras(t,40):
        if re.match(r'(?i)chapter [ivx]+',p): continue
        k+=1; add('New Thought','The Kybalion (Three Initiates, 1908)',title,ch,k,p,ST,'kybalion','The Kybalion')
# --- Oahspe
order=[x for x in pages('oahspe')]
book='Oahspe'; recs=[]
for idx,(slug,t) in enumerate(order):
    if not re.match(r'(chapter|chaper|chatper)-|oahspe$|the-voice-of-man',slug): continue
    m=re.search(r'Cha?p?a?t?p?er ([IVXLC]+)\b',t)
    if slug=='the-voice-of-man': book='The Voice of Man'
    if re.match(r'chapter-i(-\d+)?$',slug):
        pre=[norm(x) for x in t[:m.start() if m else 0].split('\n') if norm(x).strip('. ')]
        if pre and len(pre[0])<70: book=pre[0].rstrip(', ')
        if book.isupper(): book=book.title().replace("'S ","'s ")
    chn=roman(m.group(1)) if m else 0
    vs=re.split(r'\n\s*(\d{1,3})\.\s+',t)
    for j in range(1,len(vs),2):
        recs.append((idx,book,chn,vs[j],vs[j+1]))
N=len(recs)
starts=[k for k in range(1,N) if recs[k][1]!=recs[k-1][1]]
third=[min(starts,key=lambda k:abs(k-N/3)),min(starts,key=lambda k:abs(k-2*N/3))]
for k,(idx,bk,chn,v,body) in enumerate(recs):
    part=0 if k<third[0] else 1 if k<third[1] else 2
    OUT.append(None) if False else add('Faithism (Oahspe)','Oahspe: A Kosmon Bible (John Ballou Newbrough, 1882)',bk[:60],chn,v,body,ST,'oahspe:'+str(part+1),'Oahspe '+['I','II','III'][part])
# label oahspe nodes by book ranges
for part in range(3):
    ps=[p for p in OUT if p['node']=='oahspe:'+str(part+1)]
    if ps:
        lab='Oahspe %s: %s – %s'%(['I','II','III'][part],ps[0]['book'].replace(', Son of Jehovih','').replace(', Daughter of Jehovih',''),ps[-1]['book'].replace(', Son of Jehovih','').replace(', Daughter of Jehovih',''))
        for p in ps: p['node_label']=lab
# --- Urantia
UR=W+'raw/urantia/'; order=json.load(open(UR+'_order.json'))
for slug in order:
    s=open(UR+slug+'.html').read()
    pn=int(re.match(r'paper-(\d+)',slug).group(1))
    title=re.search(r'<h1[^>]*class="pap"[^>]*>(.*?)</h1>',s,re.S)
    title=norm(txt(title.group(1))) if title else slug
    part=1 if pn<=31 else 2 if pn<=56 else 3 if pn<=119 else 4
    labs={1:'Urantia Book I: Central & Superuniverses',2:'Urantia Book II: The Local Universe',3:'Urantia Book III: History of Urantia',4:'Urantia Book IV: Life & Teachings of Jesus'}
    for m in re.finditer(r'<p id="U(\d+)_(\d+)_(\d+)"[^>]*>(.*?)</p>',s,re.S):
        body=re.sub(r'<small>.*?</small>','',m.group(4),flags=re.S)
        add('Urantia Movement','The Urantia Book (1955; standardized text, urantia.org)',f'Paper {pn}: {title}'[:70],f'{m.group(2)}',m.group(3),txt(body),'urantia.org (Urantia Foundation; US public domain since 2001 ruling)','urantia:'+str(part),labs[part])
json.dump(OUT,open(W+'work/p_fringe.json','w'),ensure_ascii=False)
from collections import Counter
print(len(OUT))
for k,v in Counter((p['religion'],p['node_label']) for p in OUT).items(): print(v,k)
