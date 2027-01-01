"""Diagnose the 34-component stalls recorded by the coverage experiment."""
import argparse
from pathlib import Path
import hashlib
import itertools
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
EXE = HERE / ('joint_fold.exe' if os.name == 'nt' else 'joint_fold')
EXPECTED = '32c1137df911cf38484100c723125fd2bcceb1b181928479f3203ca3f3c17a97'


def load_paths(folder):
    buckets = [set(), set()]
    h = hashlib.sha256()
    for trim in (20, 31):
        for i in range(0, 285, 5):
            data = json.loads((folder/f'{i}-5-{trim}-16.json').read_bytes())
            assert data['plan'] == [i, 5, trim, 16]
            raw = data['text'].encode()
            assert data['sha256'] == hashlib.sha256(raw).hexdigest()
            h.update(raw)
            for line in data['text'].splitlines():
                a = line.split()
                if a[0]=='P' and int(a[5]) == 34:
                    assert a[4]=='21'
                    buckets[int(a[3])].add(a[-1])
    assert h.hexdigest() == EXPECTED and list(map(len,buckets)) == [175,894]
    return buckets


def check(folder):
    groups = load_paths(folder)
    paths = sorted(set.union(*groups))
    result = subprocess.check_output([str(EXE),'--check'], cwd=HERE,
                                     input='\n'.join(paths)+'\n',text=True,timeout=100)
    first, *rows = result.splitlines()
    tag, word = first.split()
    assert tag=='V' and len(word)==5905 and set(word)==set('1234567')
    assert {''.join(z) for z in itertools.permutations('1234567')} <= {
        word[i:i+7] for i in range(len(word)-6)}
    for line in rows:
        if line.startswith(('W ', 'U ')):
            p = HERE/('record.json' if line.startswith('W ') else 'unresolved.json')
            p.write_text(json.dumps(dict(result=line)))
            raise RuntimeError(f'Inspect {p}')
    geometry = [line for line in rows if line.startswith('B ')]
    print('bridge test', geometry)
    assert geometry == ['B 4 4 0 0 1 0 895']
    rows = [line for line in rows if not line.startswith('B ')]
    hist=[line for line in rows if line.startswith('H ')]
    print('histogram',len(hist),hist[:15])
    rows=[line for line in rows if not line.startswith('H ')]
    assert len(paths) == 895 and hist == ['H 1 10 6 5 10 0 895']
    assert len(rows)==2*len(paths)
    print('paths',len(paths),'digest',hashlib.sha256(result.encode()).hexdigest())
    for bucket in [*groups,set(paths)]:
        stats = [0]*12
        present = [0]*12
        both=0
        for i,z in enumerate(paths):
            if z not in bucket:
                continue
            pair = [list(map(int,line.split()[1:])) for line in rows[i*2:i*2+2]]
            assert [r[:2] for r in pair] == [[i,0],[i,1]]
            assert min(r[2] for r in pair)==34
            both += all(r[2]==34 for r in pair)
            for j in range(12):
                v=sum(r[j+3] for r in pair)
                stats[j]+=v
                present[j]+=v>0
        assert both == 0 and stats == present == [0, 0, 0, len(bucket), 0, 0]*2
        print('group',len(bucket),'both',both,'visits',stats,'paths by reason',present)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--build',action='store_true')
    args = parser.parse_args()
    sys.path.insert(0, str(HERE))
    import joint_fold
    if joint_fold.stopped():
        print('Incomplete, resume after release.')
        raise SystemExit(0)
    if any((HERE/f).exists() for f in ('record.json', 'unresolved.json')):
        raise RuntimeError('Inspect the earlier result')
    if args.build:
        subprocess.run([sys.executable,'-I','-B','build.py','--joint'],cwd=HERE,check=True)
    if joint_fold.stopped():
        print('Incomplete, resume after release.')
        raise SystemExit(0)
    check(args.folder)
