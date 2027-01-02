"""Offline suffix repair on the focused paths or two additional exteriors."""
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


def source(extra):
    return (EXTRA,EXTRA_HASH) if extra else (INPUT,INPUT_HASH)


def validate(out,budget,delta,extra=False):
    lines=out.splitlines()
    assert lines and lines[-1].startswith('F ')
    tag,*fields,nearest=lines[-1].split()
    b,d,shared,backward,forward,matches,legal,controls,unique,passes,best=map(int,fields)
    assert (b,d)==(budget,delta) and 0<=shared<=720
    assert backward>0 and forward>0 and 0<=legal<=(2 if extra else 88)*matches
    expected={28:2} if extra else {26:8,27:30,28:50}
    assert controls==(expected.get(b,0) if d==0 else 0)
    assert controls<=unique<=legal and 0<=passes<=unique
    assert (nearest=='-')==(unique==0)==(best==721)
    assert len(lines)==passes+1 and (not passes or best==0)
    assert all(s.startswith(f'P {21+d} ') for s in lines[:-1])
    return fields


def run(budgets,deltas,extra=False):
    path,input_hash=source(extra)
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==input_hash
    h=sha256(raw)
    for path in (EXE,Path(__file__),*(HERE/f for f in DATA)):
        h.update(sha256(path.read_bytes()).digest())
    cache=HERE/'tail_replay'/h.hexdigest()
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
                    out=subprocess.check_output([str(EXE),str(b),str(d)],cwd=HERE,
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
                validate(out,b,d,extra)
                pending.replace(target)
            data=json.loads(target.read_bytes())
            assert (data['budget'],data['delta'],data['inputs'])==(b,d,input_hash)
            out=data['output']
            assert data['digest']==sha256(out.encode()).hexdigest()
            fields=validate(out,b,d,extra)
            digest.update(out.encode())
            print(' '.join(fields),flush=True)
    print('Complete',cache,digest.hexdigest())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--budget',nargs='+',type=int,choices=range(24,33),default=[26,27,28])
    parser.add_argument('--delta',nargs='+',type=int,choices=[-1,0,1],default=[0])
    parser.add_argument('--extra',action='store_true')
    args=parser.parse_args()
    run(args.budget,args.delta,args.extra)
