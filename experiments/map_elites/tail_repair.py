"""Offline repairs for the focused suffixes and the five-gap intervals."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from two_regions import DATA, stopped

EXE=HERE/('tail_repair.exe' if os.name=='nt' else 'tail_repair')
INPUT=HERE/'tail_inputs.txt'
INPUT_HASH='59a7e0ce50227727d42fb9d0e163895ed410a73ac159fce23f0f38fcf150828f'
EXTRA=HERE/'extra_tail_inputs.txt'
EXTRA_HASH='81fb3ced41d2332a99688144ae9a84c3e47800676788afc8597f01102d9bef87'


MIDDLE=HERE/'middle_inputs.txt'
MIDDLE_HASH='80340ab6d72d19c8942345184077fb94a58036d3a1bb9103b3d03340170a257a'
# Start row -> original budget, smallest new budget, largest new budget.
WINDOWS={66:(16,12,28),63:(22,18,30),60:(25,21,32),57:(28,24,32)}


def source(extra):
    return (EXTRA,EXTRA_HASH) if extra else (INPUT,INPUT_HASH)


def validate(out,budget,delta,extra=False,middle=None):
    lines=out.splitlines()
    assert lines and lines[-1].startswith('F ')
    tag,*fields,nearest=lines[-1].split()
    b,d,shared,backward,forward,matches,legal,controls,unique,passes,best=map(int,fields)
    assert (b,d)==(budget,delta) and 0<=shared<=720
    n=9 if middle else (2 if extra else 88)
    assert backward>0 and forward>0 and 0<=legal<=n*matches
    expected={28:2} if extra else {26:8,27:30,28:50}
    if middle:
        assert not extra and d in (0,1,2)
        units,lo,hi=WINDOWS[middle]
        assert lo<=b<=hi
        expected={units:9}
    assert controls==(expected.get(b,0) if d==0 else 0)
    assert controls<=unique<=legal and 0<=passes<=unique
    assert (nearest=='-')==(unique==0)==(best==721)
    assert len(lines)==passes+1 and (not passes or best==0)
    score=(20 if middle else 21)+d
    assert all(s.startswith(f'P {score} ') for s in lines[:-1])
    return fields


def run(budgets,deltas,extra=False,middle=None):
    assert not (extra and middle)
    path,input_hash=(MIDDLE,MIDDLE_HASH) if middle else source(extra)
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==input_hash
    h=sha256(raw)
    for path in (EXE,Path(__file__),*(HERE/f for f in DATA)):
        h.update(sha256(path.read_bytes()).digest())
    cache=HERE/'tail_replay'/h.hexdigest()
    args=[str(middle)] if middle else []
    if middle:
        cache=cache/f'middle-{middle}'
    cache.mkdir(exist_ok=True,parents=True)
    digest=sha256()
    for d in deltas:
        for b in budgets:
            if stopped():
                print('Paused')
                return
            if any((HERE/f).exists() for f in ('record.json','unresolved.json')):
                raise RuntimeError('Inspect the earlier result')
            target=cache/f'{b}_{d}.json'
            pending=target.with_suffix('.pending')
            if pending.exists():
                raise RuntimeError(f'Inspect {pending}')
            if not target.exists():
                data=dict(budget=b,delta=d,inputs=input_hash)
                with pending.open('x') as f:
                    json.dump(data,f)
                try:
                    out=subprocess.check_output([str(EXE),str(b),str(d),*args],cwd=HERE,
                            input=raw.decode(),text=True,stderr=subprocess.PIPE,timeout=180)
                except (OSError,subprocess.SubprocessError) as exc:
                    data.update(error=repr(exc),output=repr(getattr(exc,'output',None)),
                                stderr=repr(getattr(exc,'stderr',None)))
                    pending.write_text(json.dumps(data))
                    raise
                data.update(output=out,digest=sha256(out.encode()).hexdigest())
                pending.write_text(json.dumps(data))
                assert json.loads(pending.read_bytes())==data
                markers=[line for line in out.splitlines() if line.startswith(('W ','U ','L '))]
                if markers:
                    name='record.json' if markers[0].startswith('W ') else 'unresolved.json'
                    with (HERE/name).open('x') as f:
                        json.dump(data,f)
                    raise RuntimeError(f'Inspect {name}')
                validate(out,b,d,extra,middle)
                pending.replace(target)
            data=json.loads(target.read_bytes())
            assert (data['budget'],data['delta'],data['inputs'])==(b,d,input_hash)
            out=data['output']
            assert data['digest']==sha256(out.encode()).hexdigest()
            fields=validate(out,b,d,extra,middle)
            digest.update(out.encode())
            print(' '.join(fields),flush=True)
    print('Complete',cache,digest.hexdigest())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--budget',nargs='+',type=int,choices=range(24,33))
    parser.add_argument('--delta',nargs='+',type=int,choices=[-1,0,1])
    parser.add_argument('--extra',action='store_true')
    parser.add_argument('--middle',type=int,choices=WINDOWS)
    args=parser.parse_args()
    if args.middle:
        if args.extra or args.budget or args.delta:
            parser.error('The middle comparison uses its own inputs, budgets and scores')
        _,lo,hi=WINDOWS[args.middle]
        run(range(lo,hi+1),(0,1,2),middle=args.middle)
    else:
        run(args.budget or [26,27,28],args.delta or [0],args.extra)
