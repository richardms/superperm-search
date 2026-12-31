"""Encode a word as an Almanac Detour file (format version 1), written from superpermutations.com/format.txt.
usage: python3 -I endetour.py N WORD OUT     (only words whose windows are never more than n letters apart)"""
import sys,lzma,hashlib,math
def tokens(w,n,ab):
    L=len(w); F=math.factorial; lim=[n-k for k in range(n+1)]
    base=[0]*(n+2)
    for k in range(1,n+1): base[k+1]=base[k]+F(k)
    ws=[];last={};lo=0
    for i,ch in enumerate(w):
        lo=max(lo,last.get(ch,-1)+1); last[ch]=i
        if i-lo+1>=n: ws.append(i-n+1)
    assert ws[0]==0 and ws[-1]==L-n and max(b-a for a,b in zip(ws,ws[1:]))<=n,'needs literals'
    out=bytearray(b'Detour\x01'+bytes([n])+ab)
    def vi(v):
        while v>127: out.append(v&127|128); v>>=7
        out.append(v)
    vi(0);vi(1);out.extend(w[:n])
    c=[0]*(n+1);g=0;i=0;end=len(ws)-1
    while i<end:
        d=next((k for k in range(1,n) if c[k]<lim[k]),None); p=ws[i]; k=ws[i+1]-p
        if d==k and w[p+n:p+n+k]==w[p:p+k][::-1]:
            g+=1;c[d]+=1
            for q in range(1,d): c[q]=0
            i+=1;continue
        j=i+1
        while j<end and ws[j+1]-ws[j]!=1 and ws[j+1]-p<=n: j+=1
        k=ws[j]-p; ref=list(w[p:p+k][::-1]); r=0
        for t,ch in enumerate(w[ws[j]+n-k:ws[j]+n]): q=ref.index(ch); ref.pop(q); r+=q*F(k-1-t)
        vi(g);vi(3+base[k]+r);g=0;c=[0]*(n+1);i=j
    vi(g);vi(0);out.extend(hashlib.sha256(w).digest())
    return bytes(out)
if __name__=='__main__':
    n=int(sys.argv[1]);w=open(sys.argv[2],'rb').read().rstrip(b'\n');ab=b'0123456789ABCD'[:n]
    assert w[:n]==ab and set(w)==set(ab)
    t=tokens(w,n,ab)
    f=[{'id':lzma.FILTER_LZMA2,'preset':9|lzma.PRESET_EXTREME,'lc':0,'lp':0,'pb':0}]
    open(sys.argv[3],'wb').write(lzma.compress(t,format=lzma.FORMAT_XZ,check=lzma.CHECK_CRC64,filters=f))
    print('n',n,'letters',len(w),'sha256',hashlib.sha256(w).hexdigest(),'token bytes',len(t))
