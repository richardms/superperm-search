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


DEEP_DIGEST='632578895b8eb3e8ae56291f85324fe36f6dbeaf8856826b643d3caebe94ab43'
COMBINED='f6d50dfb55c569bf0e308b24452e2d9faa7db5dd6986c41b6ed5572e532f7449'


def release_windows(z,ring,readings,required_gaps=EXPECTED):
    """Smallest row intervals restoring individual coverage of the original gaps.

    Keep every other entry fixed. A covering piece may retain at most one
    main contact and its reading must not use that entry. For each possible
    retained contact, find the span containing all other contact rows.
    """
    owner={}
    entry='1234567'
    rows=re.findall(r'\d(?:\[\d+\])?',z)
    for i,row in enumerate(rows):
        group,entry=visit(row,entry)
        for e in group:
            assert ring[e] not in owner
            owner[ring[e]]=i,e
    required={x:set() for x in required_gaps}
    assert not set(owner).intersection(required)
    for labels,ways in readings.items():
        targets=set(required).intersection(labels)
        if not targets:
            continue
        contacts=[owner[c] for c in labels if c in owner]
        # Removing all contacts is always an option. If a reading can
        # avoid a contact, we can leave that one occupied instead.
        choices=[None]+[e for _,e in contacts if any(e not in w for w in ways)]
        for keep in choices:
            cuts=[i for i,e in contacts if e!=keep]
            assert cuts
            for c in targets:
                required[c].add((min(cuts),max(cuts)+1))
    # For a fixed start, every gap needs one of its deletion spans
    # enclosed. Take the largest of their earliest possible ends.
    candidates=[]
    for i in range(len(rows)):
        end=max(min((b for a,b in spans if a>=i),default=len(rows)+1)
                for spans in required.values())
        if end<=len(rows):
            candidates.append((end-i,i,end))
    best=min(candidates)[0]
    return [(a,b) for width,a,b in candidates if width==best]


def checked_row(cache, family, p, groups):
    import two_regions as trial
    path=cache/f'{family}-{p[0]}.json'
    if path.with_suffix('.pending').exists():
        raise RuntimeError(f'Inspect pending output for {path}')
    saved=json.loads(path.read_bytes())
    raw=saved['output'].encode()
    assert saved['input']==trial.encode([p],groups)
    assert saved['digest']==sha256(raw).hexdigest()
    return raw,trial.check([p],raw.decode())[0]


def check_focus(cache,extended=False,export_tail=False):
    if export_tail and not extended:
        raise ValueError('Use --extended with --export-tail')
    import two_regions as trial
    results=Counter()
    h,deep,combined=sha256(),sha256(),sha256()
    groups=trial.load()
    base_plans=trial.cases('focus',groups)
    deeper=trial.cases('deep-focus',groups)
    for p,q in zip(base_plans,deeper,strict=True):
        if trial.stopped():
            print('Paused')
            return
        raw,row=checked_row(cache,'focus',p,groups)
        h.update(raw)
        if extended and row['limited']:
            assert p[:-1]==q[:-1]
            raw,row=checked_row(cache,'deep-focus',q,groups)
            deep.update(raw)
        combined.update(raw)
        if row['gap']==11:
            assert p[5]==3 and p[2] in (21,22) and not row['limited']
            results[raw.decode().splitlines()[-1].split()[-1]]+=1
    assert h.hexdigest()==DIGEST
    if extended:
        assert deep.hexdigest()==DEEP_DIGEST and combined.hexdigest()==COMBINED
        assert len(results)==88 and sum(results.values())==186
    else:
        assert len(results)==81 and sum(results.values())==165
    ring=read_rings(trial.HERE)
    readings=available(ring)
    inputs=[]
    widths=Counter()
    spellings=set()
    region_sets=set()
    for z in results:
        if trial.stopped():
            print('Paused')
            return
        assert gaps(z,ring,readings)==EXPECTED
        spans=release_windows(z,ring,readings)
        (i,j),=spans
        tokens=re.findall(r'\d(?:\[\d+\])?',z)
        assert j==len(tokens)-1
        region=''.join(tokens[i:j])
        _,start=visit(''.join(tokens[:i]),'1234567')
        entries,target=visit(region,start)
        assert (start,target)==('2415637','2134567')
        units=j-i+len(re.findall(r'\[\d{4}\]',region))
        assert units==j-i+1 and len(entries)==5*units+3
        spellings.add(region)
        region_sets.add(frozenset(ring[e] for e in entries))
        widths[j-i]+=1
        inputs.append((z,j-i))
    assert widths==({25:8,26:30,27:50} if extended else {25:8,26:28,27:45})
    if extended:
        assert len(spellings)==10 and len(region_sets)==4
    if export_tail and not trial.stopped():
        from tail_repair import INPUT, INPUT_HASH
        data=''.join(f'{width} {z}\n' for z,width in sorted(inputs)).encode()
        assert sha256(data).hexdigest()==INPUT_HASH
        if INPUT.exists():
            assert INPUT.read_bytes()==data
        else:
            with INPUT.open('xb') as f:
                f.write(data)
    print('Verified',len(results),'best spellings across',sum(results.values()),'cases')
    print('Common gaps',EXPECTED,'minimum release widths',sorted(widths.items()))


if __name__=='__main__':
    import argparse
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--extended',action='store_true')
    parser.add_argument('--export-tail',action='store_true')
    args=parser.parse_args()
    check_focus(args.cache,args.extended,args.export_tail)
