import json,glob,collections,itertools,sys
seen={}
for f in glob.glob(sys.argv[1]):
    for l in open(f):
        r=json.loads(l)
        if r.get('string'):
            s=r['string'];pos=[i for i in range(len(s)-6) if len(set(s[i:i+7]))==7];d={s[i:i+7] for i in pos}
            assert len(d)==5040
            w=collections.Counter(b-a for a,b in zip(pos,pos[1:]));w=tuple(b-a for a,b in zip(pos,pos[1:]))
            key=min(w,w[::-1]);seen.setdefault(key,[]).append((len(s),r['spec'],len(pos)-5040))
for k,v in seen.items(): print(v[0],'times',len(v),'steps',dict(collections.Counter(k)))
