import sys, lzma, time, random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from superperm.wordgen import *
from superperm.macrogen import *
from collections import Counter
N=6;BUDGET=147
VOCAB=[('23', 3), ('23', 7), ('234', 2), ('234', 6), ('3', 3), ('3', 6), ('3', 7), ('34', 2), ('34', 3), ('34', 5), ('34', 6), ('4', 1), ('4', 2), ('4', 3), ('4', 4), ('4', 5), ('4', 6)]
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
t=time.time(); ok=0; tot=0; free=[]; commits=[]; topfree=Counter()
for s in L[::100]:
    ws=to_words(s,N); tot+=1
    try: replay(ws,N)
    except ValueError: continue
    a=parse(ws,N,BUDGET,VOCAB)
    if a is None: continue
    ok+=1; commits.append(sum(c for *_,c in a))
    # count genuinely free decisions: replay and count steps with no promise open
    m=MacroBuilder(N,BUDGET,VOCAB); nf=0
    for x in a:
        if not m.frames: nf+=1; topfree[(x[0],x[1],x[2])]+=1
        assert m.push(x)
    free.append(nf)
print(f"parsed {ok}/{tot} [{time.time()-t:.0f}s]  promises per string mean {sum(commits)/ok:.1f}  top-level moves per string mean {sum(free)/ok:.1f} (of ~145 words)")
print(sorted(Counter(commits).items())); print(topfree.most_common(20))
