import sys,json,struct,re,os,math,collections;sys.path.insert(0,'/home/claude/conv')
from fgx import *;import cv2
from PIL import Image
H='/home/claude/';OUT=H+'raw/'
SK='Instruments|FlightDeck|Flightdeck|Cockpit|cockpit|Lights|lights|Effects|Autopush|Services|Human|Pushback|Immat|sp-interior|fg1000|Overhead|flightdesk|pedestal|oh-panel|PassengerSeats|Exterior'
CF={
'a320':dict(xml='legoboyvdlp/a320-family/Models/A320-200-CFM.xml',root='legoboyvdlp/a320-family',ex=r'WingtipFence|^navglass$|^Rat|Placards|NurbsPath|ULD|^Antenna2x|LockstayActuator',wheel='NLGWheels',main='MLGWheels',main_tex='Fuse-Main.png',size=4096),
'b738':dict(xml='FGMEMBERS/737-800YV/Models/737-800.xml',root='FGMEMBERS/737-800YV',ex=r'windows\.int|dorrhfront_0',main_tex='737-800.png',size=4096,win=r'windows\.ext'),
'b744':dict(xml='FGMEMBERS/747-400/Models/747-400.xml',root='FGMEMBERS/747-400',ex=r'cockpitdoor|^lav|cockpitshell|fuselage\.002_2_1|wlg_left_door\.003_0',main_tex='BOE.png',swap={'BOE.png':'Liveries/BLANK.png'},size=8192),
'a388':dict(xml='FGMEMBERS/A380-omega/Models/A380.xml',root='FGMEMBERS/A380-omega',ex=r'^shadow$|^Box01$',main_tex='F-WWDD.png',swap={'F-WWDD.png':'Liveries/blank.png'},size=4096),
'c172':dict(xml='c172p-team/c172p/Models/c172p.xml',root='c172p-team/c172p',ex=r'HotSpot|Hotspot|CowlPlugs|BeaconOffX|_interior|glas_int|courtesyon|lightlanding|lighttaxi|^landinglight$|^taxilight$|control.?lock|blocker|Propeller\.Fast|TrimWheel|bolts|breaker|Breaker|toggle|knob|TieDown|elt$|ELT|suitcase|ski|float|amphib|bush|26|36|SeatMounts|180|_180|tundra|hydro|water|rudder.?float|Float|ruddertrim|dome|Dome|ruddercable.*hinge',main_tex='fuselage.png',size=2048)}
def sig787(p,nm):
    sd='L' if re.match(r'l|Left',nm) else 'R'
    if 'wingflexer' in p or 'trim' in p:return None
    if 'hydraulic/gear/door' in p:return('door',1)
    if re.search(r'gear\[\d\]/position-norm|gear/position-norm',p):return('gear',1)
    if 'compression' in p:return('comp',1)
    if 'steering' in p:return('steer',.4 if 'norm' in p else 25)
    if 'rollspeed' in p:return('roll',1)
    if 'aileron-cmd' in p:return('rsp' if 'spoiler' in nm else 'ail')+sd,1
    if 'elevator-cmd' in p:return('elev',1)
    if 'rudder-cmd' in p:return('rud',1)
    if 'speedbrake' in p:return('spoil',1)
    if 'flap-pos-norm' in p:return('slat' if 'slat' in nm else 'flap',1)
    if 'n1' in p:return('fan',1)
    if 'reverser' in p:return('rev',1)
    return None
def sig(k,p,nm,x):
    if k=='b789':return sig787(p,nm)
    """Eigenschaft -> (Signal, Skalierung)"""
    s=p.lstrip('/')
    if k=='c172':
        fl=x['file'].lower()
        for rx,g in((r'vias-kts','kts'),(r'indicated-pitch-deg','pdeg'),(r'indicated-roll-deg','rdeg'),(r'indicated-altitude-ft$','altft'),(r'indicated-turn-rate','turn'),(r'indicated-slip-skid','slip'),(r'indicated-speed-fpm','vsf'),(r'heading-indicator/indicated-heading','hdgd'),(r'local-time-seconds','tsec'),(r'suction','suc'),(r'indicated-level-gal','fuel')):
            if re.search(rx,s):return(g,1)
        if fl=='rpm.ac' and s=='':return('rpm',1)
        if re.search('instrumentation|EGT|egt',s+fl):return None
    if re.search(r'wing\[|wiper|landing-light|inlet-flap|outflow|door-positions|controls/doors|rat/|alpha-deg|elevator-trim|stabilizer|float\[9\]' if k=='a320' else r'wing\[|wiper|controls/doors|elevator-trim$|stabilizer|tilt_deg|wing_|door-positions|yoke|glass|circuit|switch|cabin-|instrumentation|livery|open-|dip-stick|anti-ice|brake|fuel|lighting',s):return None
    if 'hydraulic/gear/door' in s:return('door',1)
    m=re.search(r'gear\[\d+\]/position-norm',s)
    if m:return('gear',1)
    if 'compression' in s:return('comp',1)
    if 'steer' in s:return('steer',30 if 'deg' in s else .4)
    if 'rollspeed' in s:return('roll',1)
    if '/n1' in s or (s=='' and nm in('Blades','Cone')) or nm in('Propeller','Spinner'):return('fan',1)
    if s=='' and 'Wheel' in nm:return('roll',1)
    if 'reverser' in s:return('rev',1)
    if 'flap-pos-norm' in s:return('flap',1)
    if 'edge-flap-pos-deg' in s:return('slat',30)
    if 'edge-slat-pos-deg' in s:return('slat',20)
    if 'flap-pos-deg' in s:return('flap',30)
    side='R' if re.search(r'right|rh|R\d?$|aileron0[456]',nm) else 'L'
    f=re.search(r'float\[(\d+)\]',s);n=int(f.group(1)) if f else -1
    if k=='a320' and f:return {1:('steer',.4),4:('elev',28),5:('elev',28),6:('ailL',24),7:('ailR',24),8:('rud',25),11:('slat',1),12:('flap',1)}.get(n)
    if 'spoiler-' in s and k=='a320':return('spoil',40)
    if k=='b738':
        if f:
            if 'tab' in nm and n==9 and 'aileron' in nm:return None
            return {7:('ailL',1),8:('ailR',1),9:('elev',1),10:('elev',1),11:('rud',1)}.get(n)
        if 'spoiler' in s:return('spoil',.9)
    if k=='b744':
        if 'aileron' in s:return('ail'+side,.35)
        if 'elevator' in s:return('elev',.38)
        if 'rudder' in s:return('rud',.4)
        if 'spoiler' in s:return('spoil',.8)
    if k=='a388':
        if 'controls/flight/rudder' in s:return('steer',.4)
        if 'rudder-pos' in s:return('rud',.42)
        if n in(9,10,11,12,13,34):return('ail'+side,1)
        if 14<=n<=17:return('elev',1)
        if 18<=n<=33:return('spoil',.8)
        return None
    if k=='c172':
        if 'left-aileron' in s:return('ailL',1)
        if 'right-aileron' in s:return('ailR',1)
        if 'elevator-pos' in s:return('elev',1)
        if 'rudder-pos' in s:return('rud',1)
    return None
def interp(t,v):
    if v<=t[0][0]:return t[0][1]
    for a,b in zip(t,t[1:]):
        if v<=b[0]:return a[1]+(b[1]-a[1])*(v-a[0])/((b[0]-a[0]) or 1)
    return t[-1][1]
def rot(ax,deg):
    a=math.radians(deg);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def ev(an,S):
    M=np.eye(4)
    for a in an:
        v=S.get(a['s'],0)*a['k'];q=interp(a['i'],v) if a.get('i') else v*a['f']+a['o'];m=np.eye(4)
        if a['t']=='translate':m[:3,3]=np.array(a['ax'])*q
        elif a['t']=='rotate':R=rot(np.array(a['ax']),q);c=np.array(a['c']);m[:3,:3]=R;m[:3,3]=c-R@c
        M=M@m
    return M
def ap(M,v):return v@M[:3,:3].T+M[:3,3]
def build(k):
    c=CF[k];ps=model(H+c['xml'],H+c['root'],[lambda q:any(s in q[len(H):] for s in SK.split('|') if not(k=='c172' and s in('Interior','Instruments')))])
    ps=[p for p in ps if not re.search(c['ex'],p['name']) and len(p['s']) and not re.search('sp-interior|fg1000|control-lock|suitcase|elt|garmin|gpsmodel|digital-clock|Battery|mag-compass|^fe',p['file']) and not(k=='b738' and re.search('738PassengerSeats',p['file']) and False)]
    seen=set();q=[]
    for p in ps:
        key=(p['name'],p['file'],len(p['s']),tuple(np.round(p['v'].mean(0),3)))
        if key in seen:continue
        seen.add(key);q.append(p)
    ps=q;un=collections.Counter()
    for p in ps:
        A=[]
        for a in p['an']:
            if a['t']=='select':continue
            s=sig(k,a['p'],p['name'],p)
            if a.get('i')==[]:a.pop('i')
            if s is None:un[a['p']]+=1;continue
            if k=='c172' and s[0]=='comp' and a['t']=='rotate':continue
            A.append(dict(mn=a.get('min'),mx=a.get('max'),t=a['t'],s=s[0],k=s[1],f=a['f'],o=a['o'],ax=a['ax'],c=a['c'],**({'i':a['i']} if a.get('i') else {})))
        # Richtungen prüfen: Hinterkante muss sich richtig bewegen
        for g in ('ailL','ailR','elev','rud','spoil'):
            if any(a['s']==g for a in A):
                v=p['v'];te=v[v[:,0]>np.percentile(v[:,0],80)];d=(ap(ev(A,{g:1}),te)-ap(ev(A,{}),te)).mean(0);want={'ailL':-d[2],'ailR':d[2],'elev':d[2],'rud':d[1],'spoil':d[2]}[g]
                if want<0:
                    for a in A:
                        if a['s']==g:a['k']*=-1
        p['A']=A
    # Synthetisches Einfahren, wo das Original die Beine nur ausblendet
    if k in('b744','a388'):
        g=[p for p in ps if ('gear.ac' in p['file']) or (p['tex'] and 'landing-gears' in p['tex'])]
        for p in g:
            if any(a['s']=='gear' and a['t']=='rotate' and abs((ap(ev(p['A'],{'gear':0}),p['v'])-ap(ev(p['A'],{'gear':1}),p['v'])).mean(0)[2])>1.2 for a in p['A']):continue
            m=(p['v'].min(0)+p['v'].max(0))/2;p['A']=[a for a in p['A'] if a['s']!='gear']
            if k=='b744':
                if m[0]<-15:t=dict(ax=[0,1,0],c=[-22,0,-2.0],i=[[0,95],[.8,0]])
                elif abs(m[1])>3:t=dict(ax=[1,0,0],c=[2.1,math.copysign(5.5,m[1]),-1.75],i=[[0,math.copysign(88,-m[1])],[.8,0]])
                else:t=dict(ax=[0,1,0],c=[5.4,0,-1.95],i=[[0,95],[.8,0]])
            else:
                if m[0]<-15:t=dict(ax=[0,1,0],c=[-17.6,0,-5.6],i=[[0,100],[.8,0]])
                elif abs(m[1])>4:t=dict(ax=[1,0,0],c=[10,math.copysign(5.5,m[1]),-5.2],i=[[0,math.copysign(88,-m[1])],[.8,0]])
                else:t=dict(ax=[0,1,0],c=[13.2,0,-6.2],i=[[0,-95],[.8,0]])
            p['A']=[dict(t='rotate',s='gear',k=1,f=1,o=0,**t)]+p['A']
        print('synthetisches Fahrwerk',len(g))
    for p in ps:
        nm=p['name'].lower()+p['file'].lower();p['gearpart']=k!='c172' and bool(('gear.ac' in nm) or (p['tex'] and re.search(r'landing-?gear|tire|wheel',p['tex'].lower())) or re.search(r'^(mgouter|mglh|mgrh|lhdrag|rhdrag|sidestr|nouter|nlower|nlink|collar|lhsteer|bearing|mlg(?!wing|gear)|sidestay)',p['name'].lower()))
    print(k,'Teile',len(ps),'ohne Signal',dict(un.most_common(6)))
    return ps
if __name__=='__main__':
    for k in sys.argv[1:]:
        ps=build(k);S=dict(gear=1,comp=0)
        al=np.concatenate([p['v'] for p in ps]);print('  Maße',np.round(al.min(0),2),np.round(al.max(0),2),'Dreiecke',sum(len(s[2])-2 for p in ps for s in p['s']))
        for p in ps:
            if re.search(r'[Ww]heel|Tire|wlg\.|blg\.',p['name']):
                v=ap(ev(p['A'],S),p['v']);w=ap(ev(p['A'],dict(gear=1,comp=1)),p['v']);u=ap(ev(p['A'],dict(gear=0,comp=0)),p['v']);print('  ',p['name'],'Mitte',np.round((v.min(0)+v.max(0))/2,2),'unten',round(v[:,2].min(),2),'comp1',round(w[:,2].min(),2),'eingefahren',np.round(u.min(0),1),np.round(u.max(0),1))
