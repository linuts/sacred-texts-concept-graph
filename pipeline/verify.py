import sqlite3,csv,sys
csv.field_size_limit(10**9)
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
db=sqlite3.connect(ROOT+'/sacred_graph.db')
q=lambda s:db.execute(s).fetchall()
print('db passages',q('select count(*) from passages'),'fts',q("select count(*) from passages_fts where passages_fts match 'mercy'"),'books',q('select count(*) from books'),'concepts',q('select count(*) from concepts'),'pc',q('select count(*) from passage_concepts'),'bc',q('select count(*) from book_concepts'),'nodes',q('select node_type,count(*) from nodes group by 1'),'edges',q('select count(*) from edges'))
n=sum(1 for _ in csv.reader(open(ROOT+'/passages.csv',encoding='utf-8')))-1; print('csv rows',n)
print('tagged passages',q('select count(distinct passage_id) from passage_concepts'))
for r,cnt in q('select religion,count(*) from passages group by 1 order by 2 desc'):
    cols=q(f"select collection,count(*) from passages where religion=? group by 1 order by 2 desc".replace('?',"'"+r.replace("'","''")+"'"))
    print(f'{r} ({cnt:,}): '+'; '.join(f'{c} {k:,}' for c,k in cols))
