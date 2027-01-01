# Boeing 787-9 aus der 787-family (GPL): GEnx-1B
import sys;sys.path.insert(0,'/home/claude/conv')
import export as X,build as BB
from export import *
RT='b787/IskenderWang_787-family'
X.CF['b789']=dict(xml=RT+'/Models/787-9-GEnx.xml',root=RT,ex=r'^zzz$',main_tex='787-9.png',size=4096)
X.CS['b789']=.72;X.POSE['b789']=(2.15,-3.67,5.0,1.9);X.LIV['b789']=((20,44,108),(120,170,215),(22.5,1.0),4.6,'787-9',(1.5,9,1.5,2.6))
DROP=r'^(l|r)hfans$|^(l|r)hfan$|^RAT|lhreversergrid$x|windows-dim|^wing$|lights\.00'
def parts():
    ps=[p for p in build('b789') if not re.search(DROP,p['name']) and not p['file'].startswith('RAT') and 'windows-bright' not in (p['tex'] or '') and 'windows-dim' not in (p['tex'] or '')]
    for p in ps:
        if p['file'].startswith('GEnx') and 'pylon' not in p['name']:p['ec']=9.42
        if p['name'] in('front','lhcone','rhcone'):p['met']='m'
        if re.search(r'eng\dfan1?$',p['name']):p['met']='f'
        if p['tex'] and 'landing-gears' in p['tex']:p['gearpart']=True
        for a in p['A']:
            if a['s']=='comp':a['k']=(.405 if p['v'].mean(0)[0]>-10 else .25)*(1/.72)
    return ps
if __name__=='__main__':
    ps=parts()
    for p in ps:
        if re.search('Wheel',p['name']):
            for S in(dict(gear=1,comp=.72),dict(gear=1,comp=0),dict(gear=0,comp=0)):
                v=ap(ev(p['A'],S),p['v']);print(p['name'],S,np.round(v.min(0),2),np.round(v.max(0),2))
    X.main('b789',ps,'b789')
