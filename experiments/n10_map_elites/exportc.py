# export archive plans that could beat the record: Q + T <= LIM. exportc.py DIR LIM OUTPREFIX   (perm index = order used by core.h, read from idx.txt)
import struct,sys,glob
exec(open('front.py').read().split('for f in glob')[0]);N=[l.strip() for l in open('idx.txt')]
for f in glob.glob(sys.argv[1]+'/ar_*.bin'):
    b=open(f,'rb').read()
    for o in range(0,len(b),sz+4):
        k,Q,T,s7,rl=struct.unpack_from('<5i',b,o)
        if Q+T<=int(sys.argv[2]):
            p=o+4+28;a=struct.unpack_from('<5040h',b,p);v=struct.unpack_from('<5040b',b,p+10080);n=f'{sys.argv[3]}_{Q}_{T}_{s7}_{rl}.sel'
            open(n,'w').write(''.join(f'{N[i+32768]} {x}\n' for i,x in zip(a,v) if x));print(n)
