"""Replay the stranded-ring experiment in bounded, resumable groups."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from joint_diag import load_paths

EXE = HERE / ('bridge_edit.exe' if os.name == 'nt' else 'bridge_edit')
FILES = ('bridge_edit.cpp', 'bridge_trace.hpp', 'coverage_first.cpp', 'second.cpp', 'escape.cpp',
         'coverage_seeds.txt', 'second_seeds.txt', 'graph.txt', 'perm.dat')


def stopped():
    signal = os.getenv('PCSHARE_REQUEST')
    return (HERE/'PAUSE').exists() or bool(signal and Path(signal).exists())


def folder():
    h = sha256()
    for p in (EXE, *(HERE/f for f in FILES)):
        h.update(sha256(p.read_bytes()).digest())
    return HERE/'bridge_replay'/h.hexdigest()


def validate(data, plan):
    assert data['plan'] == plan
    raw = data['output']
    assert sha256(raw.encode()).hexdigest() == data['digest']
    lines = raw.splitlines()
    assert lines and lines[-1].startswith('D ')
    rows = [list(map(int, line.split()[1:])) for line in lines if line.startswith('D ')]
    assert len(rows) == len(plan[1]) == sum(x.startswith('T ') for x in lines)
    assert all(len(row) == 9 and row[0] >= row[1] >= row[2] >= row[3] >= 0 and row[2] >= row[4] >= row[3] and row[2] >= row[5] >= row[6] >= 0 for row in rows)
    assert sum(row[5] for row in rows) == sum(x.startswith('P ') for x in lines)
    assert sum(int(x.split()[-1]) for x in lines if x.startswith('P ')) == sum(
        x.startswith('G ') for x in lines)
    assert all(x[:2] in ('G ', 'P ', 'D ', 'T ') for x in lines)
    return rows


def run(paths, mode):
    cache = folder()
    cache.mkdir(exist_ok=True, parents=True)
    totals = [0]*9
    best = 720
    raw = sha256()
    for i in range(0,len(paths),5):
        if stopped():
            print('Paused before next group.')
            return
        group = paths[i:i+5]
        plan = [mode, group]
        dest = cache/f'{mode}-{i}-{len(group)}.json'
        tmp = dest.with_suffix('.pending')
        if tmp.exists():
            raise RuntimeError(f'Inspect {tmp}')
        if not dest.exists():
            out = subprocess.check_output([str(EXE), mode], text=True, cwd=HERE,
                                          input='\n'.join(group)+'\n', timeout=120)
            data = dict(plan=plan, output=out, digest=sha256(out.encode()).hexdigest())
            for line in out.splitlines():
                if line.startswith(('W ', 'U ')):
                    target = HERE/('record.json' if line.startswith('W ') else 'unresolved.json')
                    target.write_text(json.dumps(data))
                    raise RuntimeError(f'Inspect {target}')
            tmp.write_text(json.dumps(data))
            validate(json.loads(tmp.read_bytes()),plan)
            tmp.replace(dest)
        data = json.loads(dest.read_bytes())
        for row in validate(data,plan):
            best = min(best,row[7])
            totals = [a+b for a,b in zip(totals,row)]
        raw.update(data['output'].encode())
        if i % 50 == 0 or i + len(group) == len(paths):
            print(mode,i+len(group),totals[:7],best,totals[-1],flush=True)
    print('Complete',cache.name,raw.hexdigest())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('coverage',type=Path)
    parser.add_argument('mode',choices=['trace','pivots'])
    parser.add_argument('--count',type=int,default=895)
    parser.add_argument('--build',action='store_true')
    args = parser.parse_args()
    if any((HERE/f).exists() for f in ('record.json','unresolved.json')):
        raise RuntimeError('Inspect saved marker')
    if stopped():
        print('Paused')
        raise SystemExit(0)
    paths = sorted(set.union(*load_paths(args.coverage)))
    assert len(paths) == 895 and 0 < args.count <= len(paths)
    if args.build:
        subprocess.run([sys.executable,'-I','-B','build.py','--bridge'],cwd=HERE,check=True)
    run(paths[:args.count],args.mode)
