import sys, glob, os, lzma
sys.path.insert(0, '/home/user/work/superperm')
from superperm import evaluate
D='/home/user/dl'
def lines(path):
    op = lzma.open if path.endswith('.xz') else open
    with op(path,'rt') as f:
        return [l.strip() for l in f if l.strip() and not l.startswith('#')]
def corpus():
    c={}
    P='/home/user/work/superperm/data/'
    c['7/5906 Egan 83']=lines(P+'known/egan_7_5906_all83.txt')
    c['7/5906 derived 135']=[lines(f)[0] for f in sorted(glob.glob(D+'/sp/superpermutations/7/7_5906_derived_*.txt'))]
    c['7/5906 Kristan']=lines(D+'/sp/superpermutations/7/7_5906_revisit_Kristan.txt')
    c['7/5905 Halfar 85']=[lines(f)[0] for f in sorted(glob.glob(D+'/halfar/ties/7/*.txt'))]
    c['7/5905 Teodorescu+TheoH 9']=[lines(f)[0] for f in sorted(glob.glob(D+'/pr57/*.txt'))]
    c['7/5905 ours']=lines(P+'n7_5905_rebuilt_from_teodorescu_kernel.txt')
    for k in ['5907-jupiter','5908-egan','5912-derived-from-872','5913-palindromic']:
        c['7/'+k]=lines(P+'known/'+k+'.txt')
    c['6/872 folder']=[lines(f)[0] for f in sorted(glob.glob(D+'/sp/superpermutations/6/872/*.txt'))]
    c['6/872 nonstandard']=lines(D+'/sp/superpermutations/6/872-nonstandard.txt')
    c['6/873 egan']=lines(D+'/sp/superpermutations/6/873-egan.txt')
    c['6/873 palindromic']=lines(D+'/sp/superpermutations/6/873-palindromic.txt')
    c['6/873 tight']=lines(D+'/sp/superpermutations/6/873-tight.txt')
    c['5/153 all 8']=lines(D+'/sp/superpermutations/5/153-chaffin.txt')
    c['5/154 tight']=lines(D+'/sp/superpermutations/5/154-tight-egan.txt')
    return c
if __name__=='__main__':
    for k,v in corpus().items():
        n=int(k[0]); ls=sorted({len(s) for s in v}); ok=all(evaluate(s,n).valid for s in v[:300])
        print(k,len(v),ls[:5],ok, len(set(v)))
