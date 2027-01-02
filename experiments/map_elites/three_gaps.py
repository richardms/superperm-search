"""Verify the three-ring boundary study and export each new exterior once."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import focus_gaps as coverage
import tail_repair as tail
import two_regions as trial

ORIGINAL='25e0c2fcc0b3ff349426029e6415ea2711eb5d079b50a737d8a57022298ac908'
DEEP='e26397ccdc5cebdc8734b6639a15169669546c1228b1e628057172d37ad23f4c'
COMBINED='3b15a71962b2b26d5f6c5a168071bfb87ba575a0f082b9f16c87e690bbfefcc9'


def representatives(cache):
    original,deep,combined=sha256(),sha256(),sha256()
    before,after=Counter(),Counter()
    groups=trial.load()
    plans=trial.cases('three',groups)
    extended=trial.cases('deep-three',groups)
    for p,q in zip(plans,extended,strict=True):
        if trial.stopped():
            return None
        raw,row=coverage.checked_row(cache,'three',p,groups)
        original.update(raw)
        if row['gap']==11:
            before[raw.decode().split()[-1]]+=1
        if row['limited']:
            assert p[:-1]==q[:-1]
            raw,row=coverage.checked_row(cache,'deep-three',q,groups)
            deep.update(raw)
        combined.update(raw)
        if row['gap']==11:
            after[raw.decode().split()[-1]]+=1
    assert (original.hexdigest(),deep.hexdigest(),combined.hexdigest())==(ORIGINAL,DEEP,COMBINED)
    assert before.total()==2801 and after.total()==3324
    assert before.keys()==after.keys() and len(after)==94
    return set(after)


def split(z,width):
    rows=re.findall(r'\d(?:\[\d+\])?',z)
    assert ''.join(rows)==z and 25<=width<=27 and len(rows)>width+1
    prefix=''.join(rows[:-width-1])
    segment=''.join(rows[-width-1:-1])
    _,start=coverage.visit(prefix,'1234567')
    entries,end=coverage.visit(segment,start)
    assert (start,end)==('2415637','2134567')
    assert len(entries)==5*(width+1)+3
    return (prefix,rows[-1]),segment


def export(paths):
    raw=tail.INPUT.read_bytes()
    assert sha256(raw).hexdigest()==tail.INPUT_HASH
    focus={z:int(w) for w,z in map(str.split,raw.decode().splitlines())}
    assert len(focus)==88 and len(paths & focus.keys())==72
    old,segments=map(set,zip(*(split(z,w) for z,w in focus.items())))
    assert len(old)==len(segments)==10
    ring=coverage.read_rings(HERE)
    ways=coverage.available(ring)
    seen,extra,widths=set(),{},Counter()
    for z in sorted(paths):
        if trial.stopped():
            return
        assert coverage.gaps(z,ring,ways)==coverage.EXPECTED
        (i,j),=coverage.release_windows(z,ring,ways)
        assert j==len(re.findall(r'\d(?:\[\d+\])?',z))-1
        exterior,segment=split(z,j-i)
        assert segment in segments
        widths[j-i]+=1
        seen.add(exterior)
        if exterior not in old:
            extra.setdefault(exterior,(z,j-i))
    assert widths=={25:10,26:34,27:50} and len(seen)==10 and len(extra)==2
    data=''.join(f'{width} {z}\n' for z,width in sorted(extra.values())).encode()
    assert sha256(data).hexdigest()==tail.EXTRA_HASH
    if trial.stopped():
        return
    if tail.EXTRA.exists():
        assert tail.EXTRA.read_bytes()==data
    else:
        with tail.EXTRA.open('xb') as f:
            f.write(data)
    print('Verified',len(paths),'paths,',len(extra),'new exteriors')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    paths=representatives(Path(sys.argv[1]))
    if paths is not None:
        export(paths)
