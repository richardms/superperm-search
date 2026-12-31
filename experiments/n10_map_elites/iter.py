# repeated: find round trips on the plan as it is, apply the best, count again. iter.py START OUT ROUNDS SEC RHOS... 
import sys,subprocess as sp,os,random
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pmn import PM
m=PM(10);cur,out,rounds,sec=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4];rh=sys.argv[5:];random.seed(1)
def chk(f):
    t=sp.run(['python3','chk.py','10',f],capture_output=True,text=True).stdout.split();return int(t[2]),int(t[4])
q,t=chk(cur);print('start',q,t,q+t,flush=True)
for r in range(rounds):
    sp.run(['python3','dumpd2.py',cur,out+'.D'],env={**os.environ,'GRP':'-'},stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    L=open(out+'.D').read().split('\n');n,na,nr=map(int,L[0].split());P=list(range(n));random.shuffle(P);inv=[0]*n
    for i,p in enumerate(P):inv[p]=i
    with open(out+'.D','w') as f:
        f.write(L[0]+'\n'+'\n'.join(L[1+P[i]] for i in range(n))+'\n');A=[]
        for l in L[n+1:n+1+na]:x=l.split();A.append(f'{inv[int(x[0])]} {inv[int(x[1])]} '+' '.join(x[2:]))
        random.shuffle(A);f.write('\n'.join(A)+'\n')
    ps=[sp.Popen(['./dfs3',cur,out+'.D',x,'0',sec,'0','1',f'{out}.{x}.cy','0'],stdout=open(f'{out}.{x}.lg','w')) for x in rh]
    [p.wait() for p in ps];best=None
    for x in rh:
        for l in open(f'{out}.{x}.lg'):pass
        for l in open(f'{out}.{x}.cy'):
            pass
    # exact effect of the kept trips: test the 40 with most cuts and 40 with least cost per cut
    C=[l.split() for x in rh for l in open(f'{out}.{x}.cy')];
    if not C:print('no trip');break
    C.sort(key=lambda z:int(z[0])-7*(int(z[1])-1));A0=m.read_sel(cur);bq,bt=q,t
    for z in C[:6]:
        b=dict(A0)
        for i in range(2,len(z),2):x=tuple(map(int,z[i]));b[m.canon(x)]=(x,int(z[i+1]))
        g=f'{out}.t';open(g,'w').write(''.join(''.join(map(str,x))+' '+str(v)+'\n' for x,v in b.values()));k=chk(g)
        if best is None or sum(k)<sum(best[0]):best=(k,z[:2]);os.replace(g,out+'.b')
    if sum(best[0])>=q+t:print('no gain',best);break
    os.replace(out+'.b',out);cur=out;q,t=best[0];print('round',r,'cuts',best[1][1],'cost',best[1][0],'-> Q',q,'T',t,'sum',q+t,'rho',flush=True)
