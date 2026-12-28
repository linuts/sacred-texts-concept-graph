import urllib.request,re,os,time,json
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
R=ROOT+'/raw/urantia/'
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) sacred-graph research'}
def get(u):
    for t in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read().decode('utf-8','replace')
        except Exception as e:
            if t==3: raise
            time.sleep(3)
slug='paper-1-universal-father'; order=[]; n=1
while slug and n<=196:
    f=R+slug+'.html'
    s=open(f).read() if os.path.exists(f) else get('https://www.urantia.org/urantia-book-standardized/'+slug)
    open(f,'w').write(s); order.append(slug)
    n+=1
    m=re.search(r'href="/urantia-book-standardized/(paper-%d-[^"]+)"'%n,s)
    if not m:
        nxt=re.findall(r'href="/urantia-book-standardized/(part-[^"]+)"',s)
        for p in nxt:
            ps=get('https://www.urantia.org/urantia-book-standardized/'+p)
            m=re.search(r'href="/urantia-book-standardized/(paper-%d-[^"]+)"'%n,ps)
            if m: break
    slug=m.group(1) if m else None
    if not slug and n<=196: print('no link to',n)
json.dump(order,open(R+'_order.json','w')); print('papers',len(order))
