"""The known strings the explore scripts read, as {name: list of strings}. A name starts with the number of symbols.

The strings of seven symbols and the list of all shortest strings of six are in this repository, under data/.
Two groups of 5,906 are read from the token table, which holds every string once: the 135 files of derived
strings in the public collection hold 134 different ones.

The strings of five symbols and the smaller groups of six are not stored here. They are in the public
collection github.com/superpermutators/superperm. Set SUPERPERM_COLLECTION to a clone of it to add them.

usage: corpus.py        prints the groups and checks their strings
"""
import lzma, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from superperm import evaluate
from superperm.tokens import decode, from_text
KNOWN=ROOT/'data/known'
ALL6=KNOWN/'n6_minimal_872_all45116.txt.xz'
def lines(path):
    op = lzma.open if str(path).endswith('.xz') else open
    with op(path,'rt') as f:
        return [l.strip() for l in f if l.strip() and not l.startswith('#')]
def files(folder,pattern):
    """the different strings of the files, one string a file"""
    return list(dict.fromkeys(lines(f)[0] for f in sorted(folder.glob(pattern))))
def table(group):
    """the strings of one group of the token table, named so that they start with 1234567"""
    rows=[l.split('\t') for l in lines(ROOT/'data/tokens/n7_known_tokens.tsv')]
    return [decode(from_text(t)) for g,_,t in rows if g==group]
def corpus():
    c={}
    c['7/5906 Egan 83']=lines(KNOWN/'egan_7_5906_all83.txt')
    c['7/5906 derived']=table('5906 derived 135')
    c['7/5906 Kristan']=table('5906 Kristan')
    c['7/5905 Halfar 85']=files(KNOWN/'5905','7-5905-*.txt')
    c['7/5905 Teodorescu+TheoH']=files(KNOWN/'5905_pr57','*.txt')
    c['7/5905 ours']=lines(ROOT/'data/n7_5905_rebuilt_from_teodorescu_kernel.txt')
    for k in ['5907-jupiter','5908-egan','5912-derived-from-872','5913-palindromic']:
        c['7/'+k]=lines(KNOWN/(k+'.txt'))
    if os.environ.get('SUPERPERM_COLLECTION'):
        P=Path(os.environ['SUPERPERM_COLLECTION'])/'superpermutations'
        c['6/872 folder']=files(P/'6/872','*.txt')
        for k in ['872-nonstandard','873-egan','873-palindromic','873-tight']:
            c['6/'+k]=lines(P/'6'/(k+'.txt'))
        c['5/153 all 8']=lines(P/'5/153-chaffin.txt')
        c['5/154 tight']=lines(P/'5/154-tight-egan.txt')
    return c
if __name__=='__main__':
    for k,v in corpus().items():
        n=int(k[0]); ls=sorted({len(s) for s in v}); ok=all(evaluate(s,n).valid for s in v[:300])
        print(k,len(v),ls[:5],ok, len(set(v)))
