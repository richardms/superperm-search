"""Replay paired repairs from the verified stranded-edit receipts, offline."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bridge_edit import stopped

EXE = HERE/('two_regions.exe' if os.name=='nt' else 'two_regions')
DIGESTS = {
    'previous': 'a113b96755d07a83a26767d8e1b20db90251485053c9a886cc5555b57dd72323',
    'changed': '404d90c56a14684af5cd71eb93f2ea476fabc3d8705b5df25a4784ed048afb27',
}
DATA = ['graph.txt','perm.dat','coverage_seeds.txt','second_seeds.txt']
SOURCE = ['two_regions.cpp','bridge_window.cpp','bridge_trace.hpp',
          'coverage_first.cpp','second.cpp','escape.cpp']
PILOT = [[0,0,8,29,-1,0,0,0,3000000],[1,0,16,29,-1,0,0,0,3000000],[2,0,20,29,-1,0,0,0,3000000],[3,1,8,19,7,0,0,0,3000000],[4,0,8,29,12,0,0,0,3000000],[5,7,10,19,8,-1,0,0,3000000],[6,7,14,21,8,1,0,0,3000000],[7,573,28,22,11,0,0,0,3000000],[8,60,8,23,11,0,0,0,3000000],[9,60,17,21,6,0,0,0,3000000]]


def tables(pivots, window):
    """Use the output directories of bridge_edit and bridge_window, respectively."""
    old, new = [], []
    for i in range(0,895,5):
        part = json.loads((pivots/f'pivots-{i}-5.json').read_bytes())
        old.extend(s.split()[1] for s in part['output'].splitlines() if s.startswith('T '))
    part = json.loads((window/'window-12-0.json').read_bytes())
    new.extend(s.split()[-1] for s in part['output'].splitlines() if s.startswith('V '))
    result = {}
    for key, values in [('previous',old),('changed',new)]:
        raw = ('\n'.join(sorted(values))+'\n').encode()
        assert sha256(raw).hexdigest()==DIGESTS[key]
        result[key] = raw
    return result


def load():
    groups = []
    for name in ('previous','changed'):
        data = (HERE/(name+'.txt')).read_bytes()
        assert sha256(data).hexdigest()==DIGESTS[name]
        groups.append(data.decode().splitlines())
    return groups


def cases(family, groups):
    # id, source, left offset, width, right padding (-1 for fixed),
    # left score change, budget units moved left, total score change, visit limit
    if family.startswith('deep-'):
        base=family[5:]
        if base.startswith('deep-') or base=='pilot':
            raise ValueError(family)
        for plan in cases(base,groups):
            yield [*plan[:-1],40000000]
        return
    if family=='pilot':
        yield from PILOT
        return
    index=0
    if family in ('fixed','lower','higher'):
        delta = {'fixed':0,'lower':-1,'higher':1}[family]
        for seed,z in enumerate(groups[1]):
            n=len(re.findall(r'\d(?:\[\d+\])?',z))
            # The alternate takes 31 rows, followed by eight fixed rows.
            for offset in range(n-39-29+1):
                yield [index,seed,offset,29,-1,delta,0,delta,12000000]
                index+=1
        return
    # Each round visits all 895 exteriors once. Spread similar sources
    # across different slices without depending on a random generator.
    for offset,width,pad,transfer,units,delta in settings(family):
        for k in range(895):
            seed = k*311 % 895
            yield [index,seed,offset,width,pad,transfer,units,delta,9000000]
            index+=1


def settings(family):
    if family=='sample':
        yield 12,26,12,0,0,0
    elif family=='paired':
        for offset in range(23):
            yield offset,29,12,0,0,0
    elif family=='focus':
        # Separate intervals keep the global score and length. A gain on
        # the left requires surrendering exactly as many rings on the right.
        for shift in (-1,1,-2,2,-3,3):
            for offset in (20,21,19,22):
                yield offset,29,12,shift,0,0
    elif family=='three':
        # The best focused pairs all moved three rings to the left.
        # Starting the right interval one row later frees one earlier row.
        for pad in (12,11,10,9):
            end=51+(12-pad)
            for start in (21,20,19,18,17,16 if pad==12 else 22):
                yield start,end-start,pad,3,0,0
    elif family=='near':
        for delta in (-1,1,2):
            for shift in (delta,0,1 if delta<0 else -1):
                for offset in (20,21,19,22):
                    yield offset,29,12,shift,0,delta
    elif family=='early':
        # Complete the earlier starts for the score-20 near setting
        # that keeps the left count and both budgets unchanged.
        for offset in range(19):
            yield offset,29,12,0,0,-1
    elif family=='early5':
        # Complete the score-20 starts for the five-ring transfer
        # to the right. The left loses five rings and the right gains four.
        for offset in range(19):
            yield offset,29,12,0,-1,-1
    elif family=='widen':
        # Widen the left interval at the boundary between the two
        # observed score-20 outcomes. The right interval stays fixed.
        for width in (30,31,32):
            for offset in range(14,20):
                yield offset,width,12,0,0,-1
    elif family=='slide':
        # Vary the boundary between the regions as well as the earlier length.
        for width in (27,28,30,31,25,26):
            for end in (49,50,48,51):
                for shift in (0,-1,1):
                    yield end-width,width,12,shift,0,0
    elif family=='units':
        for u in (-1,1,-2,2):
            for shift in (0,-1,1):
                for offset in (20,21,19,22):
                    yield offset,29,12,shift,u,0
    elif family=='units20':
        # Reuse the two one-unit panels at score 20. The left count
        # changes by 5*units+shift, the right by its negative minus one.
        for units in (1,-1):
            for shift in (0,-1,1):
                for offset in (20,21,19,22):
                    yield offset,29,12,shift,units,-1
    elif family=='interior':
        for pad in (11,10,9,8,7,6):
            for shift in (0,-1,1):
                for end in (49,50,51,52):
                    yield end-29,29,pad,shift,0,0
    elif family=='balanced':
        # Keep the left count, transfer no budget and remove one ring on
        # the right. First alter only the right padding, then extend the
        # left interval to the last safe boundary common to all sources.
        for extend in (False,True):
            for pad in (11,10,9,8):
                for start in (20,21,19,22):
                    width=51+(12-pad)-start if extend else 29
                    yield start,width,pad,0,0,-1
    elif family=='joint':
        for delta in (-1,0,1):
            for pad in (12,11,10,9):
                for width in (27,29,31):
                    for end in (49,50,51):
                        for shift in (-2,2,-1,1):
                            yield end-width,width,pad,shift,0,delta
    elif family=='exchange':
        for shift in (-1,1,-2,2):
            for offset in (0,4,8,12,16,20,22):
                yield offset,29,12,shift,0,0
    elif family=='budget':
        for u in (-1,1):
            for offset in range(0,23,2):
                yield offset,29,12,0,u,0
    elif family=='asymmetric':
        for width,pad in ((19,12),(24,10),(31,9),(34,7),(36,5)):
            for offset in range(0,52-width,3):
                yield offset,width,pad,0,0,0
    elif family=='scores':
        for delta in (-1,1,2):
            for shift in (delta,0):
                for offset in range(0,23,3):
                    yield offset,29,12,shift,0,delta
    else:
        raise ValueError(family)


def encode(plans, groups):
    return ''.join(' '.join(map(str,p))+' '+groups[int(p[4]==-1)][p[1]]+'\n' for p in plans)


def check(plans, raw):
    rows, passed = [], []
    for line in raw.splitlines():
        tag, idx, *v = line.split()
        p = plans[len(rows)]
        assert int(idx)==p[0]
        if tag=='P':
            assert len(v)==3 and int(v[0])==21+p[7]
            passed.append(v)
            continue
        assert tag=='F' and len(v)==13
        forced, fills, rev, fwd, cut, first, pairs, cross, changed, count, gap, best = map(int,v[:-1])
        assert (forced>=0)==(p[4]==-1) and 0<=fills<=4
        assert 0<=cross<=pairs and 0<=changed<=pairs and 0<=first
        assert count==len(passed)<=pairs and 0<=cut<=fills+1
        assert 0<=rev<=fills*(p[-1]+1) and 0<=fwd<=fills*(p[-1]+1)
        assert (pairs==0)==(gap==721)==(v[-1]=='-')
        assert best==min((int(x[1]) for x in passed),default=721)
        assert not count or gap==0
        if p[4]==-1:
            assert not cross and pairs<=first
        rows.append(dict(id=p[0],forced=forced,fills=fills,reverse=rev,forward=fwd,
                         limited=int(cut>0),first=first,pairs=pairs,cross=cross,
                         changed=changed,passed=count,gap=gap,best=best))
        passed=[]
    assert len(rows)==len(plans) and not passed
    return rows


def stats(rows):
    c = Counter()
    for row in rows:
        c.update({k:v for k,v in row.items() if k not in ('id','gap','forced','best')})
    return dict(c, cases=len(rows), gap=min(r['gap'] for r in rows),
                best=min(r['best'] for r in rows))

def run(family, start, count):
    groups = load()
    h = sha256()
    for p in (EXE,Path(__file__),*(HERE/f for f in DATA)):
        h.update(sha256(p.read_bytes()).digest())
    cache = HERE/'two_replay'/h.hexdigest()
    cache.mkdir(parents=True,exist_ok=True)
    plans = list(cases(family,groups))[start:start+count]
    assert len(plans)==count>0
    rows=[]
    for plan in plans:
        if stopped():
            print('Paused')
            return
        dest = cache/f'{family}-{plan[0]}.json'
        tmp = dest.with_suffix('.pending')
        if tmp.exists():
            raise RuntimeError(f'Inspect {tmp}')
        raw=encode([plan],groups)
        if not dest.exists():
            try:
                out=subprocess.check_output([str(EXE),'run'],cwd=HERE,input=raw,
                                            stderr=subprocess.PIPE,text=True,timeout=180)
            except (subprocess.SubprocessError,OSError) as exc:
                def partial(name):
                    value=getattr(exc,name,None) or ''
                    return value.decode(errors='replace') if isinstance(value,bytes) else value
                with tmp.open('x') as f:
                    json.dump(dict(input=raw,output=partial('output'),stderr=partial('stderr'),
                                   error=repr(exc)),f)
                raise
            for s in out.splitlines():
                if s.startswith(('W ','U ')):
                    name='record.json' if s.startswith('W ') else 'unresolved.json'
                    with (HERE/name).open('x') as f:
                        json.dump(dict(input=raw,output=out),f)
                    raise RuntimeError(f'Inspect {name}')
            data=dict(input=raw,output=out,digest=sha256(out.encode()).hexdigest())
            with tmp.open('x') as f:
                json.dump(data,f)
            assert json.loads(tmp.read_bytes())==data
            check([plan],out)
            tmp.replace(dest)
        d=json.loads(dest.read_bytes())
        assert d['input']==raw and sha256(d['output'].encode()).hexdigest()==d['digest']
        rows.extend(check([plan],d['output']))
    print(cache,stats(rows),flush=True)
    return cache


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('family',nargs='?',default='pilot')
    ap.add_argument('--first',type=int,default=0)
    ap.add_argument('--count',type=int,default=len(PILOT))
    ap.add_argument('--inputs',nargs=2,type=Path,metavar=('PIVOTS','WINDOW'))
    args=ap.parse_args()
    if any((HERE/f).exists() for f in ('record.json','unresolved.json')):
        raise RuntimeError('Inspect the previous result')
    if stopped():
        print('Paused')
    elif args.inputs:
        for k,raw in tables(*args.inputs).items():
            target=HERE/(k+'.txt')
            if target.exists():
                assert target.read_bytes()==raw
            else:
                with target.open('xb') as f:
                    f.write(raw)
    else:
        assert args.first>=0
        run(args.family,args.first,args.count)
