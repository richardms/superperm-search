"""Check the complete pivot run and screen distinct passes for other closed chains."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bridge_edit import folder, load_paths, stopped, validate
from coverage_audit import scan_lists
import bridge_window


def main_rings(z, ring):
    # Independently follow the rotation and join spellings in the trace.
    entry = '1234567'
    used = set()
    for size, order in re.findall(r'(\d)(?:\[(\d+)\])?', z):
        for _ in range(int(size)):
            assert ring[entry] not in used
            used.add(ring[entry])
            last = entry[-1]+entry[:-1]
            entry = last[2:]+last[1::-1]
        order = order or '321'
        entry = last[len(order):]+''.join(last[int(i)-1] for i in order)
    return frozenset(used)


def canonical(z):
    rows = re.findall(r'(\d)(?:\[(\d+)\])?',z)
    def reverse(j):
        if not j:
            return ''
        n=len(j)
        r=['']*n
        for i,x in enumerate(j):
            r[n-int(x)]=str(n-i)
        return '['+''.join(r)+']'
    return min(z,''.join(rows[i][0]+(reverse(rows[i-1][1]) if i else '') for i in reversed(range(len(rows)))))


def checked_scan(cache, paths):
    pending = next(cache.rglob('*.pending'), None)
    if pending:
        raise RuntimeError(f'Inspect {pending}')
    return scan_lists(cache, paths)


def audit(previous):
    paths = sorted(set.union(*load_paths(previous)))
    cache = folder()
    ring = {line.split()[0]:int(line.split()[1]) for line in (HERE/'perm.dat').read_text().splitlines()}
    groups, old, occupied = set(), set(), set()
    counts, swaps = Counter(), [Counter() for _ in range(3)]
    passed = {}
    raw = sha256()
    for i in range(0,895,5):
        if stopped():
            print('Paused')
            return
        data = json.loads((cache/f'pivots-{i}-5.json').read_bytes())
        rows = validate(data,['pivots', paths[i:i+5]])
        raw.update(data['output'].encode())
        for r in rows:
            counts.update(dict(zip('attempt valid changed direct nearby passes deep best nodes'.split(),r)))
        for line in data['output'].splitlines():
            a = line.split()
            if a[0] == 'T':
                occupied.add(main_rings(a[1],ring))
                old.add(tuple(a[12:]))
                for j in range(3):
                    swaps[j][int(a[5+3*j])] += 1
            if a[0] == 'P':
                z = canonical(a[1])
                best = int(a[3])
                assert a[2] == a[5] == a[6] == '0'
                passed[z] = min(passed.get(z,720),best)
            if a[0] == 'G':
                groups.add(tuple(a[1:]))
    assert raw.hexdigest() == 'd4fe3337b40d85e7ee4c4217247926fe264a19d4b6ac5314e4c5cf6d9eb7af4a'
    assert swaps == [{4:895},{2:895},{4:895}]
    assert len(occupied) == 121
    assert old == groups and len(old) == 1
    assert Counter(passed.values()) == {34:795,54:192}
    del counts['best']
    print('pivots',counts,swaps,len(passed),flush=True)
    key = bridge_window.cache_key('\n'.join(paths)+'\n')
    alternate = {}
    for drop,digest in (
        (0, '27d6e346b7e69fa63ddb3377b4150a3e8e4dd22f00aab861e67944abcf82185b'),
        (468,'c067159398d71c9ca3b2a6b6ad5a8c0d9a804f577ca0b3dff3c66d2171d7221d'),
        (670,'c75859547521b0b2508f515ad5e4cafc2396573befb774fd435ea09a4e6ec96c'),
        (712,'e14f383030b9def7ee2f41290327ffd1742d5acfc1b31d32358e2dee8713e613'),
    ):
        dest = HERE/'bridge_replay'/key/f'window-12-{drop}.json'
        data = json.loads(dest.read_bytes())
        assert sha256(data['output'].encode()).hexdigest() == data['digest'] == digest
        bridge_window.validate(data['output'],12,drop)
        for line in data['output'].splitlines():
            if line.startswith('V '):
                _, fresh, cycles, missing, best, z = line.split()
                assert fresh == '55' and cycles == '2' and 26 <= int(missing) <= 31
                alternate[z] = 21
    assert len(alternate) == 18 and not alternate.keys() & passed.keys()
    extra = checked_scan(cache,alternate)
    if extra is None or stopped():
        return
    assert extra[0][21] == 'ce9ce98adbd27923f71741259827b8e3f5574046a5fea8f8ae06db33ae7da8d2'
    print('rerouting',extra[0][21],flush=True)
    result = checked_scan(cache,{z:21 for z in passed})
    if result is not None:
        assert result[0][21] == '6ab44ca4d3395889f7369bf6ed806bdddca6c795e042da39ef3596b069e50a5c'
        print('verified', result[0][21], flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    if any((HERE/f).exists() for f in ('record.json','unresolved.json')):
        raise RuntimeError('Check the earlier result')
    audit(Path(sys.argv[1]))
