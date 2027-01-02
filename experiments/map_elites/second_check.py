"""Independent check of the second family controls using the actual letters."""
from itertools import permutations
import json, hashlib, subprocess, os, sys
from pathlib import Path

def verify(word, limit):
    if not (len(word)<=limit and set(word)==set("1234567")):
        raise ValueError("length or alphabet")
    windows={word[i:i+7] for i in range(len(word)-6)}
    if not all(''.join(p) in windows for p in permutations("1234567")):
        raise ValueError("missing permutation")

def controls(exe):
    seeds=Path('second_seeds.txt').read_text().splitlines()
    assert len(set(seeds))==len(seeds)==250
    out=subprocess.check_output([exe,'control'],text=True,timeout=55)
    rows=out.splitlines()
    assert len(rows)==500
    for i,row in enumerate(rows):
        typ,z,score,n,t,h,result,nodes,n3,gaps,best,word=row.split()
        assert typ=='V' and z==seeds[i//2] and score=='23'
        if i%2==0:
            assert (t,h,result)==('2','1','1'), (i,row[:240])
            verify(word,5905)
            assert len(word)==5905
        else:
            if result=='1':
                verify(word,5904)
                Path('record.json').write_text(json.dumps(dict(word=word,route=z)))
            assert (t,h,result)==('3','0','0'), (i,row[:240])
    return dict(seeds=len(seeds),positive=250,negative=250,sha256=hashlib.sha256(out.encode()).hexdigest())

if __name__=='__main__':
    print(json.dumps(controls('./second.exe' if os.name=='nt' else './second')))
