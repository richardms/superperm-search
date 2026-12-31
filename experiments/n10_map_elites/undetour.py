"""Decode an Almanac .detour file (format version 1). usage: undetour.py FILE OUT"""
import sys,lzma,hashlib,math
raw=lzma.decompress(open(sys.argv[1],'rb').read()); assert raw[:7]==b'Detour\x01'; n=raw[7]; p=8+n
def vi():
    global p; v=s=0
    while True:
        b=raw[p]; p+=1; v|=(b&127)<<s; s+=7
        if b<128: return v
o=bytearray(); w=b''; c=[0]*(n+1); lim=[n-k for k in range(n+1)]
while True:
    g=vi(); code=vi()
    for _ in range(g):
        d=1
        while c[d]>=lim[d]: d+=1
        t=w[:d][::-1]; w=w[d:]+t; o+=t; c[d]+=1
        for k in range(1,d): c[k]=0
    if code==0: break
    if code==1: w=raw[p:p+n]; p+=n; o+=w
    elif code==2: k=vi(); o+=raw[p:p+k]; p+=k; w=b''
    else:
        s=code-3; k=1
        while s>=math.factorial(k): s-=math.factorial(k); k+=1
        r=list(w[:k][::-1]); t=[]
        for j in range(k): f=math.factorial(k-1-j); t.append(r.pop(s//f)); s%=f
        t=bytes(t); w=w[k:]+t; o+=t
    c=[0]*(n+1)
assert hashlib.sha256(o).digest()==raw[p:p+32] and len(raw)==p+32
open(sys.argv[2],'wb').write(o); print('n',n,'letters',len(o),'hash matches')
