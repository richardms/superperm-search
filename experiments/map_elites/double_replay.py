"""Offline reproduction. Use --all for the full, resumable experiment."""
import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import permutations
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
CACHE = HERE / 'double_replay'
MODES = {(0, 4), (1, 4), (2, 4), (3, 4), (4, 11), (4, 15), (5, 11),
         (6, 11), (7, 11), (8, 11), (9, 15), (10, 15), (11, 11), (12, 11)}
EXPORT = {6: 22, 9: 24, 10: 25, 11: 24, 12: 25}
SIZES = {22: 16037, 23: 64065, 24: 17757, 25: 1412}


def digest(lines):
    return hashlib.sha256(('\n'.join(lines)+'\n').encode()).hexdigest()


def stopped():
    request = os.environ.get('PCSHARE_REQUEST')
    return (HERE/'PAUSE').exists() or bool(request and Path(request).is_file())


def inventory(book):
    offsets = Counter()
    for first, count, mode, trim, sha in book['edits']:
        assert first == offsets[mode, trim] and count > 0 and len(bytes.fromhex(sha)) == 32
        offsets[mode, trim] += count
    assert offsets == Counter({k: 250 for k in MODES})
    scans = Counter()
    for key in ('panel', 'extra'):
        for spec in book[key]:
            score, first, count, cap, sha = [23, *spec] if key == 'panel' else spec
            assert first == scans[score] and count > 0 and cap == 30000000
            assert len(bytes.fromhex(sha)) == 32
            scans[score] += count
    assert scans == Counter(SIZES)
    assert set(book['paths']) == set(map(str, SIZES))


def invoke(program, args=(), data=None):
    exe = HERE / (program + ('.exe' if os.name == 'nt' else ''))
    text = subprocess.check_output([str(exe), *map(str, args)], input=data, text=True,
                                   cwd=HERE, timeout=240)
    return text.splitlines()


def control():
    word, = invoke('double_chains', ['--control'])
    assert len(word) == 5905 and set(word) == set('1234567')
    assert {''.join(p) for p in permutations('1234567')} <= {
        word[i:i+7] for i in range(len(word)-6)}


def native(key, plan, paths):
    if key == 'edits':
        args = plan + (['--export'] if plan[2] in EXPORT else [])
        return invoke('double_edits', args)
    score, first, count, cap = ([23] + plan) if key == 'panel' else plan
    inputs = paths[score][first:first+count]
    assert len(inputs) == count
    suffix = f' 0 {cap}\n' if score == 23 else f' {cap}\n'
    return invoke('second_chains' if score == 23 else 'double_chains',
                  data=''.join(z+suffix for z in inputs))


def validate(key, spec, lines):
    *plan, sha = spec
    assert digest([l for l in lines if not l.startswith('X ')]) == sha, (key, plan)
    if key == 'edits':
        first, count, mode, trim = plan
        rows = [list(map(int, l.split()[1:])) for l in lines if l.startswith('D ')]
        assert len(rows) == count
        for i, r in enumerate(rows, first):
            assert len(r) == 17 and r[:3] == [i, mode, trim]
            assert r[6] >= r[7] >= r[9] >= r[11] >= 0
        exported = sum(l.startswith('X ') for l in lines)
        assert exported == (sum(r[9] for r in rows) if mode in EXPORT else 0)
    else:
        assert len(lines) == plan[-2]
        for line in lines:
            a = line.split()
            if key == 'panel':
                assert a[1] == a[6] == '0'
            else:
                assert len(a) == 10 and int(a[0]) == plan[0] and a[2:4] == ['0','0']


def cache_dir():
    # Changed inputs or executables start a separate cache. Include the
    # producer and consumer together to keep dependencies explicit.
    suffix = '.exe' if os.name == 'nt' else ''
    names = ['second_seeds.txt', 'graph.txt', 'perm.dat', 'double_receipts.json',
             'double_replay.py', 'second.cpp', 'escape.cpp', 'second_chains.cpp',
             'double_chains.cpp', 'double_edits.cpp']
    names.extend(name+suffix for name in ('double_edits', 'double_chains', 'second_chains'))
    stamp = hashlib.sha256()
    for name in names:
        stamp.update(hashlib.sha256((HERE/name).read_bytes()).digest())
    return CACHE / stamp.hexdigest()


def cached(key, spec, paths, folder):
    *plan, sha = spec
    out = folder / (key+'-'+sha+'.txt')
    if out.exists():
        lines = out.read_text().splitlines()
        validate(key, spec, lines)
        return lines
    lines = native(key, plan, paths)
    tmp = out.with_suffix('.pending')
    tmp.write_bytes(('\n'.join(lines)+'\n').encode())
    validate(key, spec, lines)
    tmp.replace(out)
    return lines


def record(lines, mode, ends, exported, counters):
    for line in lines:
        a = line.split()
        if a[0] == 'D':
            counters[mode, int(a[3]), 'checks'] += int(a[10])
        elif a[0] == 'H' and mode in (4, 5):
            ends[a[-1]] = (int(a[4]), -int(a[2]))
        elif a[0] == 'H':
            counters[mode, 'covered'] += 1
        elif a[0] == 'X':
            exported[EXPORT[mode]].add(a[1])


def make_paths(ends, exported, book):
    paths = {k: sorted(v) for k, v in exported.items()}
    paths[23] = sorted(ends, key=lambda z: (*ends[z], z))
    for score, count in SIZES.items():
        assert len(paths[score]) == count and digest(paths[score]) == book['paths'][str(score)]
    assert sum(n != -14 for m, n in ends.values()) == 64029
    assert sum(m == 0 for m, n in ends.values()) == 35
    return paths


def replay(book):
    folder = cache_dir()
    folder.mkdir(parents=True, exist_ok=True)
    ends, exported, counts = {}, defaultdict(set), Counter()
    for spec in book['edits']:
        if stopped():
            return False
        record(cached('edits', spec, {}, folder), spec[2], ends, exported, counts)
    print('Edit checks', sorted(counts.items(), key=str), flush=True)
    paths = make_paths(ends, exported, book)
    scans = Counter()
    for key in ('panel', 'extra'):
        for spec in book[key]:
            if stopped():
                return False
            for line in cached(key, spec, paths, folder):
                a = line.split()
                if key == 'panel':
                    scans[23, 'alternatives'] += int(a[3])
                    scans[23, '98-ring'] += any(t.startswith('3,98,') for t in a[7:])
                else:
                    scans[int(a[0]), 'alternatives'] += int(a[6])
                    scans[int(a[0]), 'covered'] += int(a[7]) == 0
    print('Chain checks', sorted(scans.items()))
    assert scans[23, '98-ring'] == 176
    assert [scans[s, 'alternatives'] for s in sorted(SIZES)] == [23090, 27109, 3797, 56]
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all', action='store_true')
    args = parser.parse_args()
    book = json.loads((HERE/'double_receipts.json').read_bytes())
    inventory(book)
    if stopped():
        print('Incomplete, resume with the same command when released.')
        return
    control()
    if args.all:
        if not replay(book):
            print('Incomplete, resume with the same command when released.')
            return
        print('Full replay passed')
    else:
        for mode, trim in sorted(MODES):
            if stopped():
                print('Incomplete, resume with the same command when released.')
                return
            spec = next(x for x in book['edits'] if x[2:4] == [mode, trim])
            validate('edits', spec, native('edits', spec[:-1], {}))
        print('Positive control and first block of each configuration passed')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    main()
