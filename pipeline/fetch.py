import json,re,os,sys,time,urllib.request,urllib.parse
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
RAW=ROOT+'/raw'
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) sacred-graph research'}
def get(url,tries=4):
    for i in range(tries):
        try:
            req=urllib.request.Request(url,headers=UA)
            with urllib.request.urlopen(req,timeout=60) as r: return r.read()
        except Exception as e:
            err=e; time.sleep(2*(i+1))
    raise err
def dl(url,path):
    p=os.path.join(RAW,path)
    if os.path.exists(p) and os.path.getsize(p)>100: return p
    d=get(url); open(p,'wb').write(d); return p
jobs=[
 ('https://cdn.jsdelivr.net/gh/thiagobodruk/bible@master/json/en_kjv.json','bible_kjv.json'),
 ('https://cdn.jsdelivr.net/gh/fawazahmed0/quran-api@1/editions/eng-mohammedmarmadu.json','quran_pickthall.json'),
 ('https://cdn.jsdelivr.net/gh/fawazahmed0/quran-api@1/info.json','quran_info.json'),
 ('https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/eng-bukhari.json','hadith_bukhari.json'),
 ('https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/eng-muslim.json','hadith_muslim.json'),
 ('https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/eng-nawawi.json','hadith_nawawi.json'),
 ('https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/eng-qudsi.json','hadith_qudsi.json'),
 ('https://cdn.jsdelivr.net/gh/gita/gita@main/data/translation.json','gita_translation.json'),
 ('https://cdn.jsdelivr.net/gh/gita/gita@main/data/verse.json','gita_verse.json'),
 ('https://cdn.jsdelivr.net/gh/gita/gita@main/data/authors.json','gita_authors.json'),
]
for n in [216,3330,16941,2526]:
    jobs.append((f'https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt',f'pg{n}.txt'))
with ThreadPoolExecutor(6) as ex:
    for p in ex.map(lambda j: dl(*j), jobs): print('ok',p,os.path.getsize(p),flush=True)
# Sefaria Mishnah
b=json.load(open(RAW+'/sefaria_books.json'))['books']
os.makedirs(RAW+'/mishnah',exist_ok=True)
sel=[x for x in b if x['language']=='English' and x['versionTitle']=='merged' and x['categories'][:1]==['Mishnah'] and len(x['categories'])>=2 and x['categories'][1].startswith('Seder') and (x['title'].startswith('Mishnah ') or x['title']=='Pirkei Avot')]
print('mishnah tractates',len(sel),flush=True)
json.dump([{'title':x['title'],'cats':x['categories'],'url':x['json_url']} for x in sel],open(RAW+'/mishnah/_list.json','w'))
with ThreadPoolExecutor(6) as ex:
    list(ex.map(lambda x: dl(x['json_url'],'mishnah/'+x['title'].replace(' ','_')+'.json'),sel))
print('mishnah done',flush=True)
# sacred-texts
SKIP=re.compile(r'/(title-page|contents|preface|introduction|start-reading|page-index|special-pages-errata|abbreviations|index|footnotes|transliteration|read/.*|appendix.*|note.*|errata.*|corrigenda.*|bibliography.*)$')
books={'granth':'shri-guru-granth-sahib','kojiki':'the-kojiki-2','jain1':'jaina-sutras-part-i','jain2':'jaina-sutras-part-ii','rigveda':'the-rig-veda','avesta1':'the-zend-avesta-part-i','avesta2':'the-zend-avesta-part-ii','avesta3':'the-zend-avesta-part-iii','dhp':'the-dhammapada-and-the-sutta-nipata','mean':'cfu-conf3','learning':'cfu-conf2','mencius':'mencius','tao1':'the-texts-of-taoism-part-i-of-ii','tao2':'the-texts-of-taoism-part-ii-of-ii','upa1':'the-upanishads-part-1-sbe01','upa2':'the-upanishads-part-ii','mahayana':'buddhist-mahayana-texts','bod':'the-book-of-the-dead','edda':'the-poetic-edda'}
def extract(html):
    s=html.decode('utf-8','replace')
    i=s.find('data-slot="ad-content">')
    if i<0: return None
    j=s.find("</article>",i)
    return s[i+len('data-slot="ad-content">'):j]
def fetch_page(args):
    key,slug=args
    out=f'{RAW}/st/{key}/'+slug.replace('/','__')+'.html'
    if os.path.exists(out): return 0
    try:
        h=get('https://sacred-texts.com/book/'+slug)
    except Exception as e:
        print('FAIL',slug,e,flush=True); return 0
    c=extract(h)
    if c is None: print('NOCONTENT',slug,flush=True); return 0
    open(out,'w').write(c); return 1
for key,book in books.items():
    os.makedirs(f'{RAW}/st/{key}',exist_ok=True)
    idx=get('https://sacred-texts.com/book/'+book).decode('utf-8','replace')
    links=list(dict.fromkeys(re.findall(r'href="/book/('+re.escape(book)+r'/[^"#?]+)"',idx)))
    links=[l for l in links if not SKIP.search('/'+l.split('/',1)[1])]
    json.dump(links,open(f'{RAW}/st/{key}/_order.json','w'))
    with ThreadPoolExecutor(8) as ex: n=sum(ex.map(fetch_page,[(key,l) for l in links]))
    print('st',key,len(links),'fetched',n,flush=True)
print('ALL DONE',flush=True)
