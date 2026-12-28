# Alias matcher over aliases.json: returns {group_id: [surface forms]} for a passage of a given tradition.
import json,re
from collections import defaultdict
def load_aliases(path):
    AL=json.load(open(path))['groups']
    gci=defaultdict(set); gcs=defaultdict(set); sc=defaultdict(lambda:defaultdict(set))
    for gid,g in AL.items():
        ex=set(g.get('exact',[])); so=set(g.get('scoped_only',[]))
        for trad,terms in g['aliases'].items():
            for t in terms:
                if t in so: sc[trad][(t if t in ex else t.lower(),t in ex)].add(gid)
                elif t in ex: gcs[t].add(gid)
                else: gci[t.lower()].add(gid)
    alt=lambda ts:r'(?<![\w])(?:'+'|'.join(re.escape(t) for t in sorted(ts,key=len,reverse=True))+r')(?![\w])'
    rci=re.compile(alt(gci),re.I); rcs=re.compile(alt(gcs))
    rsc={}
    for trad,d in sc.items():
        a=[t for (t,e) in d if not e]; b=[t for (t,e) in d if e]
        rsc[trad]=(re.compile(alt(a),re.I) if a else None,re.compile(alt(b)) if b else None,d)
    def match(text,trad):
        out=defaultdict(list)
        for m in rci.finditer(text):
            for g in gci[m.group(0).lower()]: out[g].append(m.group(0))
        for m in rcs.finditer(text):
            for g in gcs[m.group(0)]: out[g].append(m.group(0))
        for key in (trad,'*'):
            if key in rsc:
                a,b,d=rsc[key]
                for rx,e in ((a,False),(b,True)):
                    if rx:
                        for m in rx.finditer(text):
                            for g in d.get((m.group(0) if e else m.group(0).lower(),e),()): out[g].append(m.group(0))
        return out
    return AL,match
