"""Check both paired comparisons against the broader closed-chain model."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import coverage_first as trial

SUFFIX = '.exe' if os.name == 'nt' else ''
PROGRAMS = [HERE/(name+SUFFIX) for name in ('second_chains', 'double_chains')]


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def collect(folder, stamp):
    raw = hashlib.sha256()
    all_paths = {}
    by_policy = [set(),set()]
    for trim in (20,31):
        counts = [Counter(),Counter()]
        passed = [set(),set()]
        deep = [set(),set()]
        starts = [set(),set()]
        for first in range(0,285,5):
            if trial.paused():
                print('Incomplete, resume after release.')
                return None
            plan = [first,5,trim,16]
            data = json.loads((folder/('-'.join(map(str,plan))+'.json')).read_bytes())
            rows = trial.validate(data, plan, stamp)
            raw.update(data['text'].encode())
            for r in rows:
                counts[r[2]].update(generated=r[5], checks=r[6], passed=r[7], near=r[8])
            for line in data['text'].splitlines():
                if not line.startswith('P '):
                    continue
                _,i,t,p,score,best,z = line.split()
                p = int(p)
                assert all_paths.setdefault(z,int(score)) == int(score)
                by_policy[p].add(z)
                passed[p].add(z)
                starts[p].add(int(i))
                if int(best) <= 60:
                    deep[p].add(z)
        for p in (0,1):
            print(trim,p,counts[p],len(passed[p]),len(deep[p]),len(starts[p]),flush=True)
    assert raw.hexdigest() == '32c1137df911cf38484100c723125fd2bcceb1b181928479f3203ca3f3c17a97'
    print('Policy unions',list(map(len,by_policy)),len(all_paths),flush=True)
    assert list(map(len,by_policy)) == [5015,16349]
    assert Counter(all_paths.values()) == {20:7630,21:6665,22:2117,23:1094}
    return all_paths


def pairs(folder, group, lines, histogram):
    candidates = [(z,line) for z,line in zip(group,lines) if int(line.split()[3]) > 1]
    if not candidates:
        return 0,0,720
    text = ''.join(z+' 0 30000000\n' for z,_ in candidates)
    dest = folder / ('pairs-'+digest(text.encode())+'.json')
    if not dest.exists():
        out = subprocess.check_output([str(PROGRAMS[0]), '--placements'],cwd=HERE,
                                      input=text,text=True,timeout=180)
        tmp = dest.with_suffix('.pending')
        tmp.write_text(json.dumps(dict(output=out,sha256=digest(out.encode()))))
        tmp.replace(dest)
    info = json.loads(dest.read_bytes())
    assert digest(info['output'].encode()) == info['sha256']
    seq = iter(info['output'].splitlines())
    trials = possible = 0
    least = 720
    for z,line in candidates:
        placements = []
        for _ in range(int(line.split()[3])):
            head, fields = next(seq).split()
            value, *members = map(int,fields.split(','))
            assert head == 'P' and value == 6 and len(set(members)) == len(members)
            for prev in placements:
                overlap = len(prev.intersection(members))
                trials += 1
                least = min(least,overlap)
                possible += overlap <= 1
            placements.append(set(members))
        assert next(seq) == line
        assert sum(len(s)==141 for s in placements) == 1
        assert len(set.intersection(*placements)) == 141
        histogram[len(placements)] += 1
    assert next(seq,None) is None
    return trials,possible,least


def long_checks(folder, group, lines):
    # The ordinary scan flags the first affordable longer join but does
    # not try its permutations. Check those paths before counting the block.
    todo = [(z,int(line.split()[6])) for z,line in zip(group,lines) if int(line.split()[6])]
    if not todo:
        return 0,0
    exe = HERE / ('coverage_long'+SUFFIX)
    text = ''.join(z+'\n' for z,_ in todo)
    dest = folder / ('long-'+digest(exe.read_bytes()+text.encode())+'.json')
    if not dest.exists():
        out = subprocess.check_output([str(exe)],cwd=HERE,input=text,text=True,timeout=150)
        tmp = dest.with_suffix('.pending')
        tmp.write_text(json.dumps(dict(output=out,sha256=digest(out.encode()))))
        tmp.replace(dest)
    info = json.loads(dest.read_bytes())
    assert digest(info['output'].encode()) == info['sha256']
    answers = info['output'].splitlines()
    assert len(answers) == len(todo)
    attempted = 0
    for (z,expected),out in zip(todo,answers):
        visits,sites,extended,closed,cap = map(int,out.split())
        if cap or closed or sites!=expected or extended<120*sites:
            (HERE/'unresolved.json').write_text(json.dumps(dict(path=z,result=out,sites=expected)))
            raise RuntimeError('Inspect the longer-join result before resuming')
        attempted += extended
    print('Long checks',len(todo),attempted,flush=True)
    return len(todo),attempted


EXPECTED = {
    20: '8e0183c49826f05b6c74e4d704848acc8e6356b24e814e77a752bb1fac4d5c12',
    21: 'f324a3c792a7e0b4919cea7d40542a02ea5b66d13e0ec42cc19726f0232fe205',
    22: '29639a12e9f8c4f45377182362cebd46e9a4db84abeb0aa98349ebe70f05922f',
    23: 'b114d55f05ec4b345a9ba15d86135a4ce336edfd87cfc832a87915e011bf1827',
}


def scan_lists(folder, paths):
    assert set(paths.values()) <= {20,21,22,23}
    digests = {}
    bind = hashlib.sha256()
    for exe in PROGRAMS:
        bind.update(exe.read_bytes())
    folder = folder / bind.hexdigest()
    folder.mkdir(exist_ok=True)
    for score in (22,23,21,20):
        ordered = sorted(k for k,v in paths.items() if v == score)
        extra = score == 22
        summary = Counter()
        histogram = Counter()
        joined = hashlib.sha256()
        for i in range(0,len(ordered),100):
            if trial.paused():
                print('Incomplete, resume after release.')
                return
            group = ordered[i:i+100]
            text = ''.join(z+(' 30000000\n' if extra else ' 0 30000000\n') for z in group)
            dest = folder / (digest(text.encode())+'.json')
            if not dest.exists():
                out = subprocess.check_output([str(PROGRAMS[int(extra)])],cwd=HERE,input=text,
                                              text=True,timeout=180)
                data = dict(output=out,sha256=digest(out.encode()))
                tmp = dest.with_suffix('.pending')
                tmp.write_text(json.dumps(data))
                assert json.loads(tmp.read_bytes()) == data
                tmp.replace(dest)
            data = json.loads(dest.read_bytes())
            assert digest(data['output'].encode()) == data['sha256']
            joined.update(data['output'].encode())
            lines = data['output'].splitlines()
            for line in lines:
                a = line.split()
                word = a[0]=='W'
                if word or a[0] == 'U' or (a[2:4]!=['0','0'] if extra else a[1]!='0' or (score!=20 and a[6]!='0')):
                    name = 'record.json' if word else 'unresolved.json'
                    (HERE/name).write_text(json.dumps(dict(group=group,line=line)))
                    raise RuntimeError(f'Inspect {name}')
                if extra:
                    assert len(a)==10 and int(a[0])==score
                num = int(a[6 if extra else 3])
                summary.update(paths=1, placements=num, admitting=int(num>0))
            assert len(lines)==len(group)
            if score == 20:
                flagged, tried = long_checks(folder,group,lines)
                if trial.paused():
                    print('Incomplete, resume after release.')
                    return
                count, possible, least = pairs(folder,group,lines,histogram)
                assert possible == 0 and least >= 141
                summary.update(flagged=flagged, tried=tried, pairs=count)
        digests[score] = joined.hexdigest()
        print('Closed chains',score,summary,joined.hexdigest(),flush=True)
    # Score 20 is last and is the only score with the extra pair audit.
    return digests, summary, histogram


def audit(folder, paths):
    result = scan_lists(folder, paths)
    if result is None:
        return
    digests, summary, histogram = result
    assert summary['pairs'] == 1824 and summary['tried'] == 7920
    assert histogram == Counter({2:160,4:128,8:32})
    assert digests == EXPECTED
    print('All four chain lists complete',flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    if any((HERE/f).exists() for f in ('record.json','unresolved.json')):
        raise RuntimeError('Inspect the earlier result')
    if trial.paused():
        print('Replay paused')
        raise SystemExit(0)
    stamp = hashlib.sha256(b''.join(hashlib.sha256(f.read_bytes()).digest() for f in
                [trial.EXE,*[HERE/name for name in trial.FILES]])).hexdigest()
    folder = HERE/'coverage_replay'/stamp
    saved_paths = collect(folder,stamp)
    if saved_paths is not None:
        audit(folder,saved_paths)
