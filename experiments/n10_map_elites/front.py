import struct,sys,glob
# struct: int Q,T,s7,rl; long use; float gain; int16 a[5040]; int8 v[5040]; char org
sz=16+8+4+10080+5040+1;sz=(sz+7)//8*8;D={}
for f in glob.glob(sys.argv[1]+'/ar_*.bin'):
    b=open(f,'rb').read()
    for o in range(0,len(b),sz+4):
        k,Q,T,s7,rl=struct.unpack_from('<5i',b,o);org=chr(b[o+4+28+15120]);s=Q+.435*(rl+7*s7)+T
        if (k not in D) or s<D[k][0]:D[k]=(s,Q,T,s7,rl,org)
print(len(D),'cells');B={}
for s,Q,T,s7,rl,org in D.values():
    b=(org,0 if T<=30 else 1 if T<=100 else 2 if T<=250 else 3 if T<=500 else 4 if T<=800 else 5)
    if b not in B or s<B[b][0]:B[b]=(s,Q,T,s7,rl)
for b in sorted(B):print(b[0],['T<=30','T<=100','<=250','<=500','<=800','more'][b[1]],'%.1f = Q%d + T%d, short walks %d, no row %d'%B[b])
