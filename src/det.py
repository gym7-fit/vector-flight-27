import sys;sys.path.insert(0,'/home/claude/conv');from fgx import *
p,root,sk,rx=sys.argv[1:5];import re
ps=model(p,root,[lambda q:any(s in q for s in sk.split('|'))]);seen=set()
for x in ps:
    if len(x['an'])and re.search(rx,x['name']):
        for a in x['an']:
            if a['t']=='select':continue
            print(x['name'][:22],a['t'],a['p'][-34:],'f',a['f'],'o',a['o'],'ax',np.round(a['ax'],2).tolist(),'c',np.round(a['c'],2).tolist(),'i',a.get('i','')and str(a['i'])[:110],a.get('min',''),a.get('max',''))
