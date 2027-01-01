"""Check the paired trial against the archived coverage-only arm."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import joint_fold as run
from joint_diag import EXPECTED


COMBINED = {
    1: '111250f66e6e2030a1e144aca1f1dbc71f56104413f78a7d8e096fbc76e56e66',
    2: '9b27b4ada31089d0ed9be8e684c9c50d661465a9fbaf1672f3b1784504ed2751',
    3: 'b524ccd14a3e39cf5f858f051551327b0b440fb48ba7f927b271ab1c9e7d9aad',
}
CHAINS = {
    20: '7d9a6a4750f6c0254347100352a930af8dabb0276164324b951159e994574506',
    21: 'b7568556335496fc5b82d7703b8556208985ab936015993ad9a363d4779f08d5',
    22: 'efdec949cad5a0fe75a9a90fd9fda79d6cc12f41e5dd354bd18086795d7783a0',
    23: hashlib.sha256(b'').hexdigest(),
}


def previous(folder):
    raw = hashlib.sha256()
    matched = {}
    visited = set()
    for trim in (20,31):
        for i in range(0,285,5):
            data = json.loads((folder/f'{i}-5-{trim}-16.json').read_bytes())
            assert data['plan']==[i,5,trim,16]
            raw.update(data['text'].encode())
            control = []
            for line in data['text'].splitlines():
                a = line.split()
                if a[0]=='P':
                    visited.add(a[-1])
                if a[3]=='1':
                    control.append(line)
            matched[trim,i] = control
    assert raw.hexdigest()==EXPECTED and len(visited)==17506
    return matched,visited


def gather(cache, matched, trims, n=285, width=16):
    paths = {p:{} for p in (1,2,3)}
    for mode in paths:
        raw = hashlib.sha256()
        counts = Counter()
        starts,deep = set(),set()
        best = 720
        for trim in trims:
            for first in range(0,n,5):
                if run.stopped():
                    print('Incomplete, resume after release.')
                    raise SystemExit()
                plan = [first,5,trim,width,mode]
                data = json.loads((cache/('-'.join(map(str,plan))+'.json')).read_bytes())
                rows = run.validate(data,plan)
                lines = data['text'].splitlines()
                if mode==1:
                    assert lines[:-1] == matched[trim,first]
                raw.update(data['text'].encode())
                for r in rows:
                    counts.update(generated=r[5],checks=r[6],pass_count=r[7],nodes=r[10])
                    best = min(best,r[9])
                for line in lines:
                    if not line.startswith('P '):
                        continue
                    _,i,t,p,score,left,z = line.split()
                    assert int(p)==mode
                    starts.add(int(i))
                    if int(left)<=34:
                        deep.add(int(i))
                    old_score,old_left = paths[mode].get(z,(int(score),720))
                    assert old_score==int(score)
                    paths[mode][z]=(old_score,min(old_left,int(left)))
        if trims == [20,31] and n == 285 and width == 16:
            assert raw.hexdigest() == COMBINED[mode]
        print('mode',mode,'trims',trims,dict(counts),'unique',len(paths[mode]),
              'starts',len(starts),'at most 60',sum(b<=60 for _,b in paths[mode].values()),
              'at most 34',sum(b<=34 for _,b in paths[mode].values()),
              'starts at most 34',len(deep),'best',best,'digest',raw.hexdigest())
    return paths


def compare(folder):
    matched,visited=previous(folder)
    cache=run.folder()
    for trim in (20,31):
        gather(cache,matched,[trim])
    groups=gather(cache,matched,[20,31])
    deepest = {p: {z for z,(_,b) in group.items() if b<=34} for p,group in groups.items()}
    assert deepest[1] == deepest[2] and deepest[3] < deepest[1]
    assert len(deepest[1]) == 894 and len(deepest[3]) == 803
    new = {}
    for p in (2,3):
        extra = {z:a for z,a in groups[p].items() if z not in visited}
        print('novel to the previous passing lists',p,len(extra),
              'scores',Counter(a for a,b in extra.values()),
              'near',sum(b<=60 for a,b in extra.values()),
              'deep',sum(b<=34 for a,b in extra.values()))
        new.update({z:t for z,(t,b) in extra.items()})
    assert Counter(new.values()) == {20:1057, 21:637, 22:289}
    print('union of additional paths',len(new),Counter(new.values()))
    return new


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    if run.stopped():
        print('Incomplete, resume after release.')
        raise SystemExit()
    if any((HERE/f).exists() for f in ('record.json', 'unresolved.json')):
        raise RuntimeError('Inspect the earlier result')
    novel = compare(Path(sys.argv[1]))
    if '--chains' in sys.argv[2:]:
        from coverage_audit import scan_lists
        result = scan_lists(run.folder(), novel)
        if result is not None:
            digests, summary, histogram = result
            assert digests == CHAINS and not histogram
            assert summary['paths'] == 1057 and summary['flagged'] == summary['pairs'] == 0
            print('New path check complete', result, flush=True)
