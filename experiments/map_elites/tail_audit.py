"""Independently audit the best saved spelling per suffix budget and score."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import tail_repair as trial
import focus_gaps as coverage

DIGEST='77ef0617051d090e4deeb554232c7fe8e336d7bb309485f32e64e4435b537152'
EXTRA_DIGEST='a4fbed525cdad272a0d94c6d03148cd1e921ec3db7b71051a5d426e7668904f7'


def check_spelling(z,score,ring,ways):
    tokens=re.findall(r'(\d)(?:\[(\d+)\])?',z)
    assert sum(int(d)-5*(1+(len(j)==4)) for d,j in tokens)==score
    entries,_=coverage.visit(z,'1234567')
    occupied={ring[e] for e in entries}
    assert len(occupied)==len(entries)
    whole=sum(len(piece)==30 and len(occupied & piece)<=1
              and any(entries.isdisjoint(w) for w in readings)
              for piece,readings in ways.items())
    allowed=ways if score>20 else {k:v for k,v in ways.items() if len(k)==6}
    return coverage.gaps(z,ring,allowed),whole


def audit(cache,extra=False):
    source,input_hash=trial.source(extra)
    expected=EXTRA_DIGEST if extra else DIGEST
    if sha256(source.read_bytes()).hexdigest()!=input_hash:
        raise ValueError('Unexpected input set')
    ring=coverage.read_rings(HERE)
    ways=coverage.available(ring)
    h=sha256()
    for d in (0,-1,1):
        totals=Counter()
        for b in range(24,33):
            if trial.stopped():
                print('Paused')
                return
            path=cache/f'{b}_{d}.json'
            if path.with_suffix('.pending').exists():
                raise RuntimeError(f'Inspect the partial receipt for {path}')
            data=json.loads(path.read_bytes())
            assert (data['budget'],data['delta'],data['inputs'])==(b,d,input_hash)
            out=data['output']
            h.update(out.encode())
            assert sha256(out.encode()).hexdigest()==data['digest']
            fields=list(map(int,trial.validate(out,b,d,extra)))
            totals.update(dict(zip(('matches','legal','controls','unique','passes'),fields[5:10])))
            if fields[-1]==721:
                continue
            missing,whole=check_spelling(out.split()[-1],21+d,ring,ways)
            assert len(missing)==fields[-1]
            if len(missing)==8:
                print('Budget',b,'score',21+d,'uncovered',missing,'whole cycles',whole)
        print(21+d,totals)
    assert h.hexdigest()==expected
    print('Verified',expected)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--extra',action='store_true')
    args=parser.parse_args()
    audit(args.cache,args.extra)
