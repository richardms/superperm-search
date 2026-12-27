"""usage: tour_summary.py 'GLOB of t*.jsonl'"""
import sys,json,glob,collections
R=[json.loads(l) for f in glob.glob(sys.argv[1]) for l in open(f) if l.endswith('\n')]
g=collections.defaultdict(list)
for r in R: g[r['spec']].append(r['len'] or 9999)
print(len(R),'runs; lengths up to 5,910:',dict(sorted(collections.Counter(r['len'] for r in R if r['len'] and r['len']<=5910).items())))
for p,v in g.items(): print(p,'runs',len(v),'shortest',sorted(v)[:4])
