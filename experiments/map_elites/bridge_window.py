"""Rebuild the common 29-row region. Stop for any incidence witness."""
from pathlib import Path
from hashlib import sha256
import json
import os
import sys
import subprocess
import argparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bridge_edit import load_paths, stopped
EXE = HERE/('bridge_window.exe' if os.name=='nt' else 'bridge_window')


RUNTIME = ('graph.txt', 'perm.dat', 'coverage_seeds.txt', 'second_seeds.txt')


def cache_key(raw):
    h = sha256()
    for p in (EXE, *(HERE/f for f in RUNTIME)):
        h.update(sha256(p.read_bytes()).digest())
    h.update(raw.encode())
    return h.hexdigest()


def validate(out, pad, drop):
    lines = out.splitlines()
    assert lines[-1].startswith('F ')
    fields = list(map(int,lines[-1].split()[1:]))
    assert len(fields) == 16 and fields[:3] == [895,pad,drop]
    assert fields[10] >= fields[11]
    if drop:
        assert fields[5] == fields[3] + 5 and len(lines) == 1
    else:
        assert fields[5] == fields[6] and not fields[7]
        assert all(s.startswith(('A ', 'V ')) for s in lines[:-1])
        assert sum(s.startswith('A ') for s in lines) == fields[10] - 1
    assert fields[-3:] == [1,0,0]
    return fields


def run(paths, pad):
    raw = '\n'.join(paths)+'\n'
    key = cache_key(raw)
    dest = HERE/'bridge_replay'/key
    dest.mkdir(exist_ok=True,parents=True)
    for drop in (0,468,670,712):
        if stopped():
            print('Paused before next replacement')
            return
        target = dest/f'window-{pad}-{drop}.json'
        tmp = target.with_suffix('.pending')
        if tmp.exists():
            raise RuntimeError(f'Inspect {tmp}')
        if not target.exists():
            out = subprocess.check_output([str(EXE),str(pad),str(drop)],input=raw,
                                          cwd=HERE,timeout=160,text=True)
            data = dict(output=out,digest=sha256(out.encode()).hexdigest())
            if any(s.startswith(('W ', 'U ', 'H ')) for s in out.splitlines()) or out.rstrip().endswith(' 1'):
                name = 'record.json' if any(s.startswith('W ') for s in out.splitlines()) else 'unresolved.json'
                (HERE/name).write_text(json.dumps(data))
                raise RuntimeError(f'Inspect {name}')
            tmp.write_text(json.dumps(data))
            validate(json.loads(tmp.read_bytes())['output'],pad,drop)
            tmp.replace(target)
        data = json.loads(target.read_bytes())
        assert data['digest'] == sha256(data['output'].encode()).hexdigest()
        print('window',validate(data['output'],pad,drop),flush=True)
    print('Complete',key)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('coverage',type=Path)
    parser.add_argument('--pad',type=int,choices=range(13),default=12)
    parser.add_argument('--build',action='store_true')
    args = parser.parse_args()
    if any((HERE/f).exists() for f in ('record.json','unresolved.json')):
        raise RuntimeError('Inspect the earlier result')
    if stopped():
        print('Paused')
        raise SystemExit(0)
    if args.build:
        subprocess.run([sys.executable,'-I','-B','build.py','--window'],cwd=HERE,check=True)
    paths = sorted(set.union(*load_paths(args.coverage)))
    assert len(paths) == 895
    run(paths,args.pad)
