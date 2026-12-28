import sys,os,re,json
sys.argv=['x']
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
src=open(ROOT+'/pipeline/fetch.py').read()
exec(src[:src.find('def get')]) if False else None
exec(src.split('# Sefaria Mishnah')[0].split('for n in')[0]) if False else None
import urllib.request,time
from concurrent.futures import ThreadPoolExecutor
RAW=ROOT+'/raw'
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) sacred-graph research'}
def get(url,tries=4):
    for t in range(tries):
        try:
            req=urllib.request.Request(url,headers=UA)
            with urllib.request.urlopen(req,timeout=60) as r: return r.read()
        except Exception as e:
            if t==tries-1: raise
            time.sleep(2+t*3)
i=src.find('SKIP=re.compile'); j=src.find('books={'); k=src.find("for key,book in books.items():")
exec(src[i:j])
exec(src[src.find('def extract'):k])
books={'liberal':'the-book-of-the-law-liber-al-vel-legis-sub-figura-ccxx','discordia':'eso-pridisc','hgate':'heaven-s-gate-texts','dzyan':'the-secret-doctrine','aradia':'aradia-or-the-gospel-of-the-witches','swed':'heaven-and-hell','oahspe':'oahspe-a-kosmon-bible-in-the-words-of-jehovih-and-his-angel-embassadors','csci':'science-and-health-with-key-to-the-scriptures','kyb':'the-kybalion'}
ONLY={'dzyan':re.compile(r'seven-stanzas-from-the-book-of-dzyan')}
for key,book in books.items():
    os.makedirs(f'{RAW}/st/{key}',exist_ok=True)
    idx=get('https://sacred-texts.com/book/'+book).decode('utf-8','replace')
    links=list(dict.fromkeys(re.findall(r'href="/book/('+re.escape(book)+r'/[^"#?]+)"',idx)))
    links=[l for l in links if '/read/' not in l]
    if key in ONLY: links=[l for l in links if ONLY[key].search(l)]
    else: links=[l for l in links if not SKIP.search('/'+l.split('/',1)[1])]
    json.dump(links,open(f'{RAW}/st/{key}/_order.json','w'))
    with ThreadPoolExecutor(8) as ex: n=sum(ex.map(fetch_page,[(key,l) for l in links]))
    print('st',key,len(links),'fetched',n,flush=True)
# Urantia
os.makedirs(RAW+'/urantia',exist_ok=True)
idx=get('https://www.urantia.org/urantia-book-standardized/').decode('utf-8','replace') if True else ''
open(RAW+'/urantia/_index.html','w').write(idx)
links=list(dict.fromkeys(re.findall(r'href="(?:https://www\.urantia\.org)?(/urantia-book-standardized/[^"#?]+)"',idx)))
links=[l for l in links if re.search(r'/(foreword|paper-\d+)',l)]
json.dump(links,open(RAW+'/urantia/_order.json','w'))
def fu(l):
    out=RAW+'/urantia/'+l.rstrip('/').split('/')[-1]+'.html'
    if os.path.exists(out): return 0
    try: open(out,'wb').write(get('https://www.urantia.org'+l)); return 1
    except Exception as e: print('FAIL',l,e,flush=True); return 0
with ThreadPoolExecutor(6) as ex: n=sum(ex.map(fu,links))
print('urantia',len(links),'fetched',n)
print('ALL DONE',flush=True)
