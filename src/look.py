import sys,os,collections;sys.path.insert(0,'/home/claude/conv');from fgx import *
p,root=sys.argv[1:3];skip=sys.argv[3].split('|') if len(sys.argv)>3 else []
ps=model(p,root,[lambda q:any(s in q for s in skip)])
print(p,'Teile',len(ps),'Dreiecke',sum(len(s[2])-2 for x in ps for s in x['s']));f=collections.Counter(x['file'] for x in ps);print(dict(f))
P=collections.defaultdict(lambda:collections.defaultdict(list))
for x in ps:
    for a in x['an']:P[a['t']+' '+a['p']][x['name']].append(1)
for k in sorted(P):print(k,'|',' '.join(list(P[k])[:7])[:110],len(P[k]))
