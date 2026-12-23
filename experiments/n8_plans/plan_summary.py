import sys,json,glob,collections
R=[json.loads(l) for f in glob.glob(sys.argv[1]+'/w*.jsonl') for l in open(f) if l.endswith('\n')]
P=[r for r in R if r['kind']=='plan'];U=[r for r in R if r['kind']=='run']
print(len(U),'runs',sum(r['steps'] for r in U)/1e6,'million moves',len(P),'plans turned into strings; shortest',min((r['len'] for r in P),default=None))
d=collections.defaultdict(list)
for r in P: d[r['Q'],r['T']].append(r['len'])
for k in sorted(d,key=lambda k:min(d[k])): print('Q',k[0],'T',k[1],'plans',len(d[k]),'shortest',min(d[k]))
f=collections.defaultdict(list)
for r in U: f[r['group']].append((r['Q']+r['E'],r['Q'],r['E']))
print('best run ends by group (Q+E, Q, E):',{g:sorted(v)[0]+(len(v),) for g,v in sorted(f.items())})
