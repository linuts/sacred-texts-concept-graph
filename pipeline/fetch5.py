import sys,os,re,json,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
RAW=ROOT+'/raw'
src=open(ROOT+'/pipeline/fetch.py').read()
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) sacred-graph research'}
def get(url,tries=4):
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60) as r: return r.read()
        except Exception as e:
            if t==tries-1: raise
            time.sleep(2+t*3)
k=src.find("for key,book in books.items():")
exec(src[src.find('def extract'):k])
books={'apoc':'the-apocrypha','lost':'the-lost-books-of-the-bible','eden':'the-forgotten-books-of-eden','didache':'the-didache','gmary':'chr-apo-marym',
'masnavi':'the-masnavi-i-ma-navi','alchemy':'the-alchemy-of-happiness','yetzirah':'sepher-yetzirah','zohar':'zohar-bereshith-to-lekh-lekha',
'lotus':'saddharma-pundarika-or-the-lotus-of-the-true-law','gateless':'the-gateless-gate','milinda1':'the-questions-of-king-milinda-part-i','milinda2':'the-questions-of-king-milinda',
'manu':'the-laws-of-manu','vishnu':'the-vishnu-purana','atharva':'the-hymns-of-the-atharvaveda','sama':'hymns-of-the-samaveda','hatha':'hatha-yoga-pradipika','iching':'the-i-ching',
'nihon0':'shi-nihon0','nihon1':'shi-nihon1','nihon2':'shi-nihon2','nihon3':'shi-nihon3','chaldean':'the-chald-an-oracles-of-zoroaster'}
DROP=re.compile(r'(^|/)(read/|page-index|special-pages|errata|addenda|title-page|list-of-illustrations|illustrations|plate-|contents|table-of-contents)')
for key,book in books.items():
    os.makedirs(f'{RAW}/st/{key}',exist_ok=True)
    try: idx=get('https://sacred-texts.com/book/'+book).decode('utf-8','replace')
    except Exception as e: print('IDXFAIL',key,e,flush=True); continue
    links=list(dict.fromkeys(re.findall(r'href="/book/('+re.escape(book)+r'/[^"#?]+)"',idx)))
    links=[l for l in links if not DROP.search(l.split('/',1)[1])]
    if not links: links=[book]
    json.dump(links,open(f'{RAW}/st/{key}/_order.json','w'))
    with ThreadPoolExecutor(8) as ex: n=sum(ex.map(fetch_page,[(key,l) for l in links]))
    print('st',key,len(links),'fetched',n,flush=True)
print('ALL DONE',flush=True)
