# control: none of the 4 known tilings may be lost: each must still lie in an open part; then solve that part's path with the pair allowed
import json,os,subprocess
from cover import load
no,h,C=load('m_g024_91');g=lambda x,v:x[1:7]+x[0]+x[7] if v=='8' else x[int(v)+1:]+x[:int(v)-1]+x[int(v)]+x[int(v)-1]
S=json.load(open('t2/g024_91_2840.json'))
for n in range(4):
    R=dict(l.split() for l in open(f'pl/r_g024_91_1_{n}.sel') if l.split()[1]!='0')
    def inn(c):
        x=c[2]
        for i in range(c[3]):
            v=c[4][i%len(c[4])]
            if R.get(x)!=v:return False
            x=g(x,v)
        return True
    P={i for i,c in enumerate(C) if (c[3],c[0]//c[1]) in((112,56),(63,42)) and inn(c)};cov={o for i in P for o in C[i][5]}
    k=[z for z in S['open'] if set(z[1])<=P];print(n,'columns',len(P),'orbits covered',len(cov),'open parts containing it',len(k),[len(z[1]) for z in k])
    if k:
        d=f't2/c{n}';os.makedirs(d,exist_ok=True);json.dump({'open':[k[0]],'done':0,'nodes':0,'found':[],'sec':0},open(d+'/g024_91_2840.json','w'))
        print(subprocess.run(['python3','split.py','g024_91','2840','5','25',d],env=dict(os.environ,PAIR='1'),capture_output=True,text=True).stdout[-300:])
