"""Reconstruct the individual coverage gaps of the best focused paths."""
from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
import json
import sys
import re


def read_rings(folder):
    return {line.split()[0]:int(line.split()[1])
            for line in (folder/'perm.dat').read_text().splitlines()}


def visit(z, entry, rotation_only=False):
    seen=set()
    for size, order in re.findall(r'(\d)(?:\[(\d+)\])?',z):
        for _ in range(int(size)):
            assert entry not in seen
            seen.add(entry)
            last=entry[-1]+entry[:-1]
            entry=last[2:]+last[1::-1]
        if rotation_only:
            continue
        order=order or '321'
        entry=last[len(order):]+''.join(last[int(i)-1] for i in order)
    return frozenset(seen),entry


def available(ring):
    readings=defaultdict(set)
    for pattern,target in [('6',840),('66666',504)]:
        size=len(readings)
        for entry in ring:
            way,end=visit(pattern,entry,rotation_only=pattern=='6')
            assert end==entry
            labels=frozenset(ring[x] for x in way)
            assert len(labels)==6*len(pattern)
            readings[labels].add(way)
        assert len(readings)-size==target
    return readings


def gaps(z,ring,readings):
    entries,_=visit(z,'1234567')
    main={ring[e] for e in entries}
    assert len(entries)==len(main)
    missing=set(range(720))-main
    for labels,ways in readings.items():
        if len(main & labels)<=1 and any(entries.isdisjoint(w) for w in ways):
            missing.difference_update(labels)
    return tuple(sorted(missing))


EXPECTED=(30,190,232,334,477,552,592,608,669,693,695)
DIGEST='f617928c7462441348035786176a9a9068e59d2c8ca0a72c7f658e8133d756b7'


def check_focus(cache):
    import two_regions as trial
    results=Counter()
    h=sha256()
    groups=trial.load()
    for p in trial.cases('focus',groups):
        if trial.stopped():
            print('Paused')
            return
        path=cache/f'focus-{p[0]}.json'
        if path.with_suffix('.pending').exists():
            raise RuntimeError(f'Inspect pending output for {path}')
        saved=json.loads(path.read_bytes())
        raw=saved['output'].encode()
        assert saved['input']==trial.encode([p],groups)
        assert saved['digest']==sha256(raw).hexdigest()
        h.update(raw)
        row=trial.check([p],raw.decode())[0]
        if row['gap']==11:
            assert p[5]==3 and p[2] in (21,22) and not row['limited']
            results[saved['output'].splitlines()[-1].split()[-1]]+=1
    assert h.hexdigest()==DIGEST
    assert len(results)==81 and sum(results.values())==165
    ring=read_rings(trial.HERE)
    readings=available(ring)
    for z in results:
        if trial.stopped():
            print('Paused')
            return
        assert gaps(z,ring,readings)==EXPECTED
    print('Verified 81 best spellings across 165 cases. Common gaps',EXPECTED)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    check_focus(Path(sys.argv[1]))
