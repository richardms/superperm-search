import json,glob,sys
for d in sys.argv[1:]:
    for f in sorted(glob.glob(d+'/*.json')):
        s=json.load(open(f));print(f.split('/')[-1][:-5],'%.3f%%'%(100*s['done']),'open',len(s['open']),'nodes',s['nodes'],'sec',round(s['sec']),s['found'])
