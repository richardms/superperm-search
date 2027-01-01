"""Local paired comparison. Cache small slices, tagged by executable and data."""
from pathlib import Path
from hashlib import sha256
import json
import os
import sys
import subprocess
import time
import argparse

HERE = Path(__file__).resolve().parent
EXE = HERE / ('joint_fold.exe' if os.name=='nt' else 'joint_fold')
FILES = ('joint_fold.cpp','coverage_first.cpp','second.cpp','escape.cpp',
         'second_seeds.txt','coverage_seeds.txt','graph.txt','perm.dat')


def stopped():
    p = os.getenv('PCSHARE_REQUEST')
    return bool(p and Path(p).exists()) or (HERE/'PAUSE').exists()


def folder():
    h = sha256()
    for p in [EXE, *[HERE/name for name in FILES]]:
        h.update(sha256(p.read_bytes()).digest())
    return HERE/'joint_replay'/h.hexdigest()


def validate(data, plan):
    text = data['text']
    assert data['plan']==plan and sha256(text.encode()).hexdigest()==data['sha256']
    start,n,trim,width,mode = plan
    fields = [s.split() for s in text.splitlines()]
    assert fields[-1][0]=='R' and all(a[0] in ('P','D') for a in fields[:-1])
    assert len(fields[-1]) == 3
    rated, offers = map(int, fields[-1][1:])
    assert rated >= 0 and offers >= 0
    if mode == 1 or rated == 0:
        assert rated == offers == 0
    rows = [list(map(int,a[1:])) for a in fields if a[0]=='D']
    assert [r[:5] for r in rows]==[[i,t,mode,trim,width] for i in range(start,start+n) for t in (0,1)]
    for r in rows:
        assert len(r)==11 and r[5]>=r[6]>=r[7]>=0
        assert r[7]==sum(a[0]=='P' and list(map(int,a[1:4]))==r[:3] for a in fields)
    return rows


def run(plans):
    cache=folder()
    cache.mkdir(exist_ok=True,parents=True)
    for plan in plans:
        if stopped():
            print('Incomplete, resume after release.')
            return
        t=time.monotonic()
        path=cache/('-'.join(map(str,plan))+'.json')
        tmp = path.with_suffix('.pending')
        if tmp.exists():
            raise RuntimeError(f'Inspect pending receipt {tmp}')
        if not path.exists():
            text=subprocess.check_output([str(EXE),*map(str,plan)],cwd=HERE,text=True,timeout=160)
            data=dict(plan=plan,text=text,sha256=sha256(text.encode()).hexdigest())
            for prefix,name in [('W ','record.json'),('U ','unresolved.json')]:
                if any(x.startswith(prefix) for x in text.splitlines()):
                    (HERE/name).write_text(json.dumps(data))
                    raise RuntimeError(f'Inspect {name}')
            tmp.write_text(json.dumps(data))
            validate(json.loads(tmp.read_bytes()),plan)
            tmp.replace(path)
        data=json.loads(path.read_bytes())
        rows=validate(data,plan)
        print(plan,round(time.monotonic()-t,2),[sum(r[j] for r in rows) for j in (6,7,8)],
              min(r[9] for r in rows),data['text'].splitlines()[-1],flush=True)
    print('Complete',cache.name,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first',type=int)
    parser.add_argument('count',type=int)
    parser.add_argument('trim',type=int)
    parser.add_argument('width',type=int)
    parser.add_argument('--modes',nargs='+',type=int,default=[1,2,3])
    parser.add_argument('--build',action='store_true')
    a=parser.parse_args()
    assert 0<=a.first<285 and 0<a.count<=285-a.first and 1<=a.trim<=40 and 0<a.width<=256
    assert set(a.modes)<={1,2,3}
    if any((HERE/name).exists() for name in ('record.json','unresolved.json')):
        raise RuntimeError('Review saved result')
    if stopped():
        print('Incomplete, resume after release.')
        sys.exit()
    if a.build:
        subprocess.run([sys.executable,'-I','-B','build.py','--joint'],cwd=HERE,check=True)
    run([[i,min(5,a.first+a.count-i),a.trim,a.width,p]
         for i in range(a.first,a.first+a.count,5) for p in a.modes])
