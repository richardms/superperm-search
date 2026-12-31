import sys
from adj import comps
c,s=comps(sys.argv[1]);open(sys.argv[2],'w').write(''.join(f'{w} {k}\n' for w,k in c.items()))
