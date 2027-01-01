"""Run coverage-first comparisons from this directory with assertions enabled."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
EXE = HERE / ('coverage_first.exe' if os.name == 'nt' else 'coverage_first')
FILES = ('coverage_first.cpp', 'second.cpp', 'escape.cpp', 'graph.txt', 'perm.dat',
         'second_seeds.txt', 'coverage_seeds.txt')


def paused():
    req = os.environ.get('PCSHARE_REQUEST')
    return bool(req and Path(req).exists()) or (HERE/'PAUSE').exists()


def validate(data, plan, stamp):
    start, n, trim, width = plan
    assert data['plan'] == plan and data['stamp'] == stamp
    raw = data['text']
    assert sha256(raw.encode()).hexdigest() == data['sha256']
    fields = [s.split() for s in raw.splitlines()]
    assert all(a[0] in ('D','P') for a in fields)
    rows = [list(map(int,a[1:])) for a in fields if a[0]=='D']
    assert [r[:5] for r in rows] == [[i,t,p,trim,width] for i in range(start,start+n)
                                    for t in (0,1) for p in (0,1)]
    for r in rows:
        assert len(r)==11 and r[5]>=r[6]>=r[7]>=0
        assert r[7]==sum(a[0]=='P' and list(map(int,a[1:4]))==r[:3] for a in fields)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first',type=int)
    parser.add_argument('count',type=int)
    parser.add_argument('trim',type=int)
    parser.add_argument('width',type=int)
    parser.add_argument('--build',action='store_true')
    args=parser.parse_args()
    assert 0<=args.first<285 and 0<args.count<=285-args.first and 1<=args.trim<=40 and 0<args.width<=256
    if any((HERE/p).exists() for p in ('record.json','unresolved.json')):
        raise RuntimeError('Review saved result')
    if paused():
        print('Incomplete, resume after release.')
        return
    if args.build:
        subprocess.run([sys.executable,'-I','-B','build.py','--coverage'],cwd=HERE,check=True)
    stamp=sha256(b''.join(sha256(f.read_bytes()).digest() for f in
                [EXE, *[HERE/name for name in FILES]])).hexdigest()
    cache=HERE/'coverage_replay'/stamp
    cache.mkdir(parents=True,exist_ok=True)
    t0=time.monotonic()
    for start in range(args.first,args.first+args.count,5):
        if paused():
            print('Incomplete, resume after release.')
            return
        plan=[start,min(args.first+args.count-start,5),args.trim,args.width]
        out=cache/('-'.join(map(str,plan))+'.json')
        if not out.exists():
            text=subprocess.check_output([str(EXE),*map(str,plan)],cwd=HERE,text=True,timeout=100)
            data=dict(plan=plan,stamp=stamp,text=text,sha256=sha256(text.encode()).hexdigest())
            for prefix,name in [('W ', 'record.json'), ('U ', 'unresolved.json')]:
                if any(l.startswith(prefix) for l in text.splitlines()):
                    (HERE/name).write_text(json.dumps(data))
                    print('Stopped for review', name)
                    return
            tmp=out.with_suffix('.pending')
            tmp.write_text(json.dumps(data))
            validate(json.loads(tmp.read_bytes()),plan,stamp)
            tmp.replace(out)
        data=json.loads(out.read_bytes())
        rows=validate(data,plan,stamp)
        print(plan,round(time.monotonic()-t0,2),[[sum(r[j] for r in rows if r[2]==p)
              for j in (6,7,8)] for p in (0,1)],min(r[9] for r in rows),flush=True)
    print('Complete',stamp,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    main()
