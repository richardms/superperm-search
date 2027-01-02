"""Transfer the two fixed interval replacements to the extended comparison."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import focus_gaps as coverage
import middle_gaps as base
import middle_audit
import two_regions as paired
from tail_audit import check_spelling

DEEP='00eb02f4899338ca867cabe5ce606fe0a69bfe6cb3f6402e627994e22da3bb67'
COMBINED='9dc5a395a76d0cce20b88434f75f1a6a089ccc2681d26624fc880e0aedea8f36'


def audit(cache):
    original,deep,combined=sha256(),sha256(),sha256()
    groups=paired.load()
    paths=Counter()
    count=0
    plans=paired.cases('near',groups)
    extensions=paired.cases('deep-near',groups)
    for p,q in zip(plans,extensions,strict=True):
        if p[7]!=-1:
            break
        if paired.stopped():
            return
        raw,row=coverage.checked_row(cache,'near',p,groups)
        original.update(raw)
        if 3580<=p[0]<7160 and row['limited']:
            assert p[:-1]==q[:-1]
            raw,row=coverage.checked_row(cache,'deep-near',q,groups)
            deep.update(raw)
            count+=1
        combined.update(raw)
        if row['gap']==5:
            assert not row['limited']
            paths[raw.decode().split()[-1]]+=1
    assert original.hexdigest()==base.DIGEST and count==1696
    assert (deep.hexdigest(),combined.hexdigest())==(DEEP,COMBINED)
    assert paths.total()==328 and len(paths)==76
    ring=coverage.read_rings(HERE)
    ways=coverage.available(ring)
    loops={k:v for k,v in ways.items() if len(k)==6}
    starts,depths=Counter(),Counter()
    seen=set()
    for z in sorted(paths):
        if paired.stopped():
            return
        assert check_spelling(z,20,ring,ways)[0]==base.GAPS
        (i,j),=coverage.release_windows(z,ring,loops,base.GAPS)
        starts[i]+=1
        rows=re.findall(r'\d(?:\[\d+\])?',z)
        assert ''.join(rows)==z and j-i==15
        assert ''.join(rows[i-3:j+3])=='5[213]4664666466636666[4132]5666'
        for pad,word,score in [(0,'64666466636666[4312]',20),
                               (3,'6666[4321]666646646666[4321]6666',21)]:
            prefix=''.join(rows[:i-pad])
            _,start=coverage.visit(prefix,'1234567')
            _,target=coverage.visit(''.join(rows[i-pad:j+pad]),start)
            assert coverage.visit(word,start)[1]==target
            new=prefix+word+''.join(rows[j+pad:])
            if score==20:
                assert check_spelling(new,score,ring,ways)[0]==(59,460,477,672)
            else:
                assert new not in seen
                seen.add(new)
                depths.update(middle_audit.check_pass(new,ring,ways))
    assert starts=={64:8,65:38,66:30}
    assert depths=={0:912,3:76,4:76}
    print('Verified',len(paths),'paths. Branch depths',dict(depths))
    return seen


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    audit(Path(sys.argv[1]))
