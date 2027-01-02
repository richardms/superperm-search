"""A smaller set of mandatory main contacts suffices for the same obstruction."""
from collections import Counter
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import forced_core as fc

CONTACTS=frozenset({
    0,3,5,12,13,16,18,21,27,30,35,45,49,51,52,53,
    57,63,65,69,70,72,73,76,77,109,111,114,117,121,127,137,
    143,145,148,152,153,155,162,165,167,168,170,172,173,174,184,187,
    197,204,205,211,213,225,228,230,237,238,246,250,251,253,254,256,
    257,270,271,274,284,294,295,299,302,303,308,309,313,314,330,335,
    336,337,339,350,351,355,356,359,384,385,386,388,389,390,396,397,
    399,403,404,422,423,425,431,438,439,441,443,453,480,481,484,493,
    504,519,526,537,545,546,547,551,558,559,561,577,578,579,580,588,
    589,596,600,611,612,615,618,622,633,638,645,648,650,651,653,656,
    659,662,665,668,669,680,713,
})


def prove():
    ring=fc.coverage.read_rings(HERE)
    ways=fc.coverage.available(ring)
    common=fc.footprint(fc.EXAMPLE,ring)
    assert len(CONTACTS)==151 and CONTACTS<common
    assert CONTACTS.isdisjoint(fc.REQUIRED)
    pool=[p for p in ways if len(CONTACTS&p)<=1]
    loops=[p for p in pool if len(p)==6]
    cycles=[p for p in pool if len(p)==30]
    assert (len(loops),len(cycles))==(504,25)
    depths=Counter()
    visits=0
    for cycle in cycles:
        if fc.stopped():
            return
        d,n=fc.obstruction(CONTACTS,fc.REQUIRED,cycle,loops)
        depths[d]+=1
        visits+=n
    assert depths=={0:17,1:3,2:1,3:1,6:1,9:1,11:1} and visits==521
    print(len(loops),'loops',len(cycles),'cycles',visits,'states',dict(depths))
    return visits


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    prove()
