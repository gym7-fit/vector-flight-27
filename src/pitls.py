import sys;sys.path.insert(0,'/home/claude/conv');from build import *
C={'a320':'legoboyvdlp/a320-family/Models/A320-200-CFM.xml','b738':'FGMEMBERS/737-800YV/Models/737-800.xml','b744':'FGMEMBERS/747-400/Models/747-400.xml','a388':'FGMEMBERS/A380-omega/Models/A380.xml'}
SKP='Lights|lights|Effects|Autopush|Services|Human|Pushback|Immat|A320-216|CFM56|LWing|RWing|PassengerSeats'
for k in (sys.argv[1:] if __name__=="__main__" else []):
    ps=model(H+C[k],H+CF[k]['root'],[lambda q:any(s in q[len(H):] for s in SKP.split('|'))]);F=collections.OrderedDict()
    for p in ps:F.setdefault(p['file'],[]).append(p)
    print('##',k)
    for f,l in F.items():
        lo=np.min([p['v'].min(0) for p in l],0).round(1).tolist();hi=np.max([p['v'].max(0) for p in l],0).round(1).tolist();print(f,len(l),sum(len(s[2])-2 for p in l for s in p['s']),lo,hi)
    for p in ps:
        if re.search(r'(?i)screen|^pfd$|canvas',p['name']+' '+(p['tex'] or '')) and max(p['v'].max(0)-p['v'].min(0))>.12:print('   ',p['file'][:18],p['name'],p['tex'],sum(len(s[2])-2 for s in p['s']),p['v'].min(0).round(2).tolist(),p['v'].max(0).round(2).tolist())
