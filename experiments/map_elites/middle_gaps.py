"""Rebuild the nine five-gap inputs from the initial score-20 comparison."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import focus_gaps as coverage
import tail_repair as trial
import two_regions as paired
from tail_audit import check_spelling

DIGEST='f200b30483f8f3d2601610653579e596e5e51bea15b912dac61f157d56e352db'
GAPS=(24,59,460,477,672)
IDS=(3721,3839,3862,3980,4098,4121,4239,4357,4380)


def verify(z,ring,ways):
    gaps,whole=check_spelling(z,20,ring,ways)
    assert gaps==GAPS and whole==0
    loops={k:v for k,v in ways.items() if len(k)==6}
    assert coverage.release_windows(z,ring,loops,gaps)==[(66,81)]
    rows=re.findall(r'\d(?:\[\d+\])?',z)
    assert ''.join(rows)==z
    _,start=coverage.visit(''.join(rows[:66]),'1234567')
    region=''.join(rows[66:81])
    entries,end=coverage.visit(region,start)
    assert region=='64666466636666[4132]5'
    assert (start,end,len(entries))==('2415736','2435167',82)


def export(cache):
    groups=paired.load()
    ring=coverage.read_rings(HERE)
    ways=coverage.available(ring)
    h=sha256()
    selected={}
    audited={}
    counts=Counter()
    for p in paired.cases('near',groups):
        if p[7]!=-1:
            break
        if trial.stopped():
            return
        raw,r=coverage.checked_row(cache,'near',p,groups)
        h.update(raw)
        counts[r['gap']]+=1
        if r['gap']>8:
            continue
        z=raw.decode().split()[-1]
        if z not in audited:
            gaps,_=check_spelling(z,20,ring,ways)
            assert coverage.gaps(z,ring,ways)==gaps
            audited[z]=gaps
        assert len(audited[z])==r['gap']
        if r['gap']==5:
            assert not r['limited'] and p[2:8]==[20,29,12,0,0,-1]
            verify(z,ring,ways)
            selected[p[0]]=z
    assert h.hexdigest()==DIGEST and counts.total()==10740
    assert [counts[k] for k in range(5,9)]==[9,54,181,570]
    assert len(audited)==452 and tuple(selected)==IDS
    assert len(set(selected.values()))==9
    data=''.join(f'{i} {z}\n' for i,z in selected.items()).encode()
    assert sha256(data).hexdigest()==trial.MIDDLE_HASH
    if trial.stopped():
        return
    if trial.MIDDLE.exists():
        assert trial.MIDDLE.read_bytes()==data
    else:
        with trial.MIDDLE.open('xb') as f:
            f.write(data)
    print('Verified',len(audited),'distinct saved paths and exported',len(selected))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    export(Path(sys.argv[1]))
