"""Recount the published paired trials, or reproduce one or more of them.
Run from experiments/map_elites after build.py --second. No cloud account needed.
"""
from pathlib import Path
import collections
import functools
import hashlib
import json
import re
import os
import sys
import importlib.util

def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()

def module():
    spec=importlib.util.spec_from_file_location("second_run",Path("second_run.py"))
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def reverse_join(j):
    n=len(j)
    return ''.join(str(n-j.index(str(i))) for i in range(n,0,-1))

@functools.lru_cache(maxsize=200000)
def canonical(z):
    rows=re.findall(r"(\d)(?:\[([1-4]+)\])?",z)
    def j(t):
        return '['+reverse_join(t)+']' if t else ''
    r=''.join(rows[i][0]+(j(rows[i-1][1]) if i else '') for i in reversed(range(len(rows))))
    return min(z,r)

def receipt(v):
    s=v['summary']
    assert len(s)==40 and s[3]==v['plan'][3] and s[9]==0
    assert all(x[0] in "BHTAG" for x in v["events"])
    assert digest(''.join(l+'\n' for l in v['events'])+'S '+' '.join(map(str,s))+'\n')==v["sha256"]
    near=collections.Counter()
    for line in v['events']:
        if not line.startswith('H '):continue
        _,z,t,k,n=line.split()
        if int(k)<=60:near[int(t)]+=1
    assert [near[i] for i in range(6)]==s[28:34]
    r={k:v[k] for k in ('plan','summary','sha256')}
    if v['plan'][0]>=4:
        a,=[x for x in v['events'] if x.startswith("A ")]
        r['high']=list(map(int,a.split()[1:]))
        assert len(r['high'])==13
    return r

def summarize(trials):
    r={}
    for arm in sorted({x['plan'][0] for x in trials}):
        sub=[x for x in trials if x['plan'][0]==arm]
        assert len(sub)==25
        starts=set()
        for i,x in enumerate(sub):
            a,first,size,draws,seed=x['plan']
            assert a==arm and first==(i*10*73)%250 and size==10
            assert x['summary'][:3]==[arm,first,seed]
            starts.update((first+j*73)%250 for j in range(size))
        assert len(starts)==250
        summary=[sum(c) for c in zip(*(x['summary'] for x in sub))]
        r[str(arm)]=dict(edits=summary[3],valid=summary[4],distinct_within_trials=summary[5],
                         dfs_nodes=summary[7],best=min(x['summary'][8] for x in sub),
                         caps=summary[9],offered=summary[10:16],checked=summary[16:22],
                         near=summary[28:34])
        if arm>=4:
            a=[sum(c) for c in zip(*(x['high'] for x in sub))]
            r[str(arm)].update(high=a[1:5],with_hole=a[5:9],without_hole=a[9:13],
                               best_high=min(x['high'][0] for x in sub))
    return r

def details(trials):
    arms=collections.defaultdict(dict)
    for v in trials:
        seen=arms[v['plan'][0]]
        for l in v['events']:
            if not l.startswith("H "):continue
            _,z,t,k,_=l.split()
            if int(k)>60:continue
            key=canonical(z)
            seen[key]=min(seen.get(key,721),int(k))
    return {str(a):dict(count=len(rows),by_left=sorted([k,n] for k,n in collections.Counter(rows.values()).items()),
                        digest=digest(''.join(z+'\n' for z in sorted(rows)))) for a,rows in arms.items()}

def export(folders):
    trials=[]
    for folder in folders:
        parts=sorted(Path(folder).glob("part-*.json"))
        assert len(parts)==25
        for i,p in enumerate(parts):
            batch=json.loads(p.read_bytes())
            assert batch['job']['index']==i
            trials.extend(batch['result']['trials'])
    rows=[receipt(x) for x in trials]
    out=dict(summary=summarize(rows),distinct=details(trials),trials=rows)
    Path("second_results.json").write_text(json.dumps(out,separators=(',',':'))+'\n',encoding='utf8')
    print(json.dumps(out['summary']),json.dumps(out['distinct']))

def main():
    if sys.argv[1:2]==['export']:
        export(sys.argv[2:])
        return
    data=json.loads(Path('second_results.json').read_bytes())
    rows=data['trials']
    assert summarize(rows)==data['summary']
    print(json.dumps(data['summary']),flush=True)
    if len(sys.argv)==1:return
    m=module()
    runs=[]
    indices=range(len(rows)) if sys.argv[1]=='all' else map(int,sys.argv[1:])
    cache=Path('second_replay')
    cache.mkdir(exist_ok=True)
    for i in indices:
        request = os.getenv("PCSHARE_REQUEST")
        if Path("PAUSE").is_file() or (request and Path(request).is_file()):
            print("Incomplete replay. Resume with the same command to finish checks and any requested export.")
            return
        p=cache/f"{i}.json"
        if p.exists():
            v=json.loads(p.read_bytes())
        else:
            v=m.trial(rows[i]['plan'])
            m.save(p,v)
        assert receipt(v)==rows[i],i
        print("matched",i,flush=True)
        runs.append(v)
    if sys.argv[1]=='all':
        assert details(runs)==data['distinct']
        selected={}
        for v in runs:
            for event in v['events']:
                if not event.startswith("H "):continue
                _,z,t,left,_=event.split()
                if int(left)>34:continue
                assert (int(t),int(left)) in {(0,30),(1,34)}
                k=canonical(z)
                assert selected.setdefault(k,int(t))==int(t)
        a=sorted(selected,key=lambda k:(selected[k],k))
        text='\n'.join(a)+'\n'
        assert digest(text)=="255294ede53111f0098cc3f44f23355221d5d8fa04d87e8d3712afc7c4c769d3"
        target=Path('derived.txt')
        if target.exists():assert target.read_text()==text
        else:target.write_bytes(text.encode())

if __name__=="__main__":
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    main()
