import sys
sys.argv=['x']
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root (scripts live in pipeline/)
exec(open(ROOT+'/pipeline/fetch.py').read().split('# Sefaria Mishnah')[0].replace("for n in [216,3330,16941,2526]","for n in [17,348,18947]"))
src=open(ROOT+'/pipeline/fetch.py').read()
i=src.find('SKIP=re.compile'); j=src.find('books={'); k=src.find("for key,book in books.items():")
exec(src[i:j])
exec(src[src.find('def extract'):k])
books={'pyt':'the-pyramid-texts','enuma':'ane-enuma','ishtar':'ane-ishtar','gilg':'the-epic-of-gilgamish','popol':'the-popol-vuh','thomas':'chr-thomas','pistis':'pistis-sophia','herm':'the-corpus-hermeticum','enoch':'the-book-of-enoch','jubilees':'the-book-of-jubilees','theogony':'the-theogony-of-hesiod','orphic':'the-hymns-of-orpheus','mab':'the-mabinogion','kumulipo':'the-kumulipo','kebra':'the-kebra-nagast','kalevala':'the-kalevala','mandaean':'gnostic-john-the-baptizer-selections-from-the-mand-an-john-book','enneads':'the-six-enneads','walam':'the-walam-olum'}
exec(src[k:])
