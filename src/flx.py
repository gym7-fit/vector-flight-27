# Verkehrsflugzeuge mit echten Formen: Quellmodelle (GPL) lesen, sichtbare Haut auswählen, Zeichnungs-Atlas (Fenster, Türen, Blechstöße) backen, vereinfachen, Bewegungen auf Starrkörper-Teile abbilden
# Nur neutrale Vorlagen ohne Airline: wo es keine gibt (ATR, 757, 777, A350), bleibt die Haut weiß und Fenster, Türen und Stöße werden selbst gezeichnet (flxbake.py)
import sys,re,os,json,struct,zlib,math,collections;sys.path.insert(0,'/home/claude/conv')
import numpy as np,numba as nb
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
R_='/home/claude/raw/';A_='/home/claude/ai/';TX=R_+'ai_tex/'
OWN=['a320','a20n','a21n','b738','b38m','b744','b789','a388']
EXT={'e190':('E-jet-family','XMLs/ERJ-190-Model.xml'),'a332':('A330-200','Models/A330-243.xml'),'a359':('A350XWB','Models/A350XWB-900.xml'),'b77w':('777','Models/777-300ER.xml'),'b752':('757-200','Models/757-200.xml'),'b763':('767-300','Models/767-300.xml'),'at72':('ATR-72-500','Models/ATR-72-500.xml')}
# einzige erlaubte Bildvorlagen je Muster (Blanko-Bemalungen und reine Flügel-/Fahrwerksbilder)
TEXOK={'e190':{'blank190':'e190_blank190.png','blank':'e190_blank190.png','erj-wing':'e190_wing.png'},'a332':{'243_blank':'a332_243.png','223_blank':'a332_223.png','wings_main':'a332_wings_main.png','wings_tail':'a332_wings_tail.png'},'a359':{'wings':'a359_wings.png'},'b763':{'tfl':'b763_template.png','wings':'b763_Wings.png'}}
SK='nterior|light|Light|Flightdeck|flightdeck|abin|ockpit|Service|Pushback|Stair|Followme|Catering|Baggage|OHpanel|pedestal|panel|Panel|Instrument|Effect|Human|Immat|Operation|Ground|shadow|/seats|RAT'
XN=r'(?i)flare$|nav$|flash$|^beacon0|spot$|light|lamp|shadow|orelinh|jour|interior|seat|floor|PropBlur|hotspot|cockpit(?!windows)|inside|tunnel|pilot|static|vgen|strobe|PropBlades4|reverse_open|open[01]$|doorint|\.in$|DoorLInt|DoorRInt|StairH|Stairs|ils$|wheaters|text|apos|Glass_Fuselage'
def rodr(ax,deg):
    a=math.radians(deg);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def interp(t,v):
    if v<=t[0][0]:return t[0][1]
    for a,b in zip(t,t[1:]):
        if v<=b[0]:return a[1]+(b[1]-a[1])*(v-a[0])/((b[0]-a[0]) or 1)
    return t[-1][1]
def ev(an,S):
    M=np.eye(4)
    for a in an:
        v=S.get(a['s'],0)*a['k'];q=interp(a['i'],v) if a.get('i') else v*a['f']+a['o']
        if a.get('mn') is not None:q=max(q,a['mn'])
        if a.get('mx') is not None:q=min(q,a['mx'])
        m=np.eye(4)
        if a['t']=='t':m[:3,3]=np.array(a['x'])*q
        elif a['t']=='r':R=rodr(a['x'],q);c=np.array(a['c']);m[:3,:3]=R;m[:3,3]=c-R@c
        M=M@m
    return M
TEX={}
def lumtex(im):
    a=np.asarray(im.convert('RGBA')).astype(np.float32);l=(a[...,0]*.35+a[...,1]*.45+a[...,2]*.2)/255;al=a[...,3]/255;return np.where(al<.5,.06,l).astype(np.float32)
def own(k):
    """Simulatorpaket lesen: Dreiecke, Normalen, UV, Bewegungen"""
    b=open(R_+f'air/{k}.bin','rb').read();hl=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+hl]);B=4+hl;s=h['s'];P=[]
    for j,m in enumerate(h['mesh']):
        if m.get('w') and m['w']!=(1 if k=='b38m' else 2):continue
        if k=='b744' and m['n']==47:continue
        if re.search(r'neocab|carpet|ceiling|bulkhead',m['t'] or ''):continue
        q=np.frombuffer(b,dtype=[('p','<i2',3),('a','<i2'),('n','i1',3),('b','i1'),('c','u1',4),('u','<u2',2)],count=m['v'],offset=B+m['o']);I=np.frombuffer(b,'<u4' if m['v']>65535 else '<u2',m['i'],B+m['io']).reshape(-1,3).astype(int)
        v=q['p']*s;n=q['n']/127.;u=np.array(m['u'][:2])+q['u']/65535.*np.array(m['u'][2:]);u[:,1]=1-u[:,1];t=m['t']
        if t and t not in TEX:
            TEX[t]=lumtex(Image.open(R_+'air/'+t))
            if re.search(r'_(fusemain|737800|boe|fwwdd|7879)\.webp',t) and os.path.exists(R_+f'air/{k}_det.webp'):  # Fenster stehen in der Detailkarte
                H,W=TEX[t].shape;w=np.asarray(Image.open(R_+f'air/{k}_det.webp').convert('RGB').getchannel(0).resize((W,H),Image.BILINEAR))/255.;w=np.clip((w-.3)/.4,0,1);TEX[t]=(TEX[t]*(1-w)+.05*w).astype(np.float32)
        an=[dict(t=a['t'],s=a['s'],k=a.get('k',1),f=a['f'],o=a['o'],x=a['x'],c=a['c'],i=sorted(a['i']) if a.get('i') else None,mn=a.get('mn'),mx=a.get('mx')) for a in h['nodes'][m['n']]['a']]
        P.append(dict(name=f'{j}',v=v[I],n=n[I],uv=u[I],tex=t,rgb=np.full(len(I),float(q['c'][:,:3].mean()/255)),an=an,g=bool(m.get('g') or m['m']=='w' or t=='b789_window.webp'),m=m['m'],src=t))
    return P
def extsig(k,a,nm):
    p=a['p'].lstrip('/');f=re.search(r'float\[(\d+)\]',p);f=int(f[1]) if f else -1;sd='R' if re.search(r'1$' if k=='a332' else r'(?i)right|^R|_R|\.r$|aileron1' if k=='a359' else r'(?i)right|^R|_R|\.r$|R$|aileron2',nm) else 'L'
    if a['t']=='spin':return ('roll',1) if 'rollspeed' in p or 'tyre' in nm else ('fan',1)
    if re.search(r'wiper|door-positions|trim|CLalpha|wingflex|stabilizer|altitude|livery|airspeed|strobe',p):return None
    if 'position-norm' in p and 'gear' in p:return 'gear',1
    if 'compression' in p or (k,f) in {('a332',2),('a332',3),('a332',9),('a332',4),('a332',5),('a359',0),('a359',1),('a359',2),('a359',8),('a359',9),('a359',10),('b77w',0),('b77w',1),('b77w',2),('b763',4)}:return 'comp',1
    if 'steer' in p or nm in('front.strut.high.2','front.strut.low','nose.scissor.down','nose.scissor.up') or (k=='e190' and p.endswith('flight/rudder')):return None
    if 'reverser' in p or (k,f) in {('a332',6),('a332',7),('b77w',6),('b752',6),('b752',7),('b763',5)}:return 'rev',1
    if 'flap-pos' in p or (k,f)==('a332',14) or p.endswith('/slats'):return 'flap',1
    if 'speedbrake' in p or (k,f) in {('a332',13),('a359',3),('b752',4),('b752',5)}:return 'spoil',1
    if 'spoilers' in p:return 'spoil',50
    if 'spoiler' in nm:return None
    if 'aileron' in p or (k,f)==('a332',11):return 'ail'+sd,20 if 'deg' in p else 1
    if 'elevator' in p or (k,f)==('a332',10):return 'elev',20 if 'deg' in p else 1
    if 'rudder' in p or (k,f)==('a332',12):return 'rud',20 if 'deg' in p else 1
    return None
def extx(k):
    from fgx import model
    r,g=EXT[k];ps=model(A_+r+'/'+g,A_+r,[lambda q:bool(re.search(SK,q[len(A_):].split('/',1)[1]))]);P=[];cy=lambda q:np.asarray(q)[...,[1,2,0]]
    for p in ps:
        if not p['s'] or re.search(XN,p['name']) or re.search('PWeng|seats|staff',p['file']) or (k=='b763' and re.search('-ba.ac|door.ac',p['file'])) or p['tex'] in('transparent.png','lights.png','light_spot.png','testitesti.png','signs.png'):continue
        V=[];U=[];N=[];rgb=[];v=p['v'];cr=math.cos(math.radians(p['crease'] or 40));F=[]
        for f,m,q in p['s']:
            if (f&15)!=0 or len(q)<3:continue
            X=v[[c[0] for c in q]];n=np.cross(X,np.roll(X,-1,0)).sum(0);l=np.linalg.norm(n)
            if l<1e-9:continue
            F.append((q,n,n/l,m))
        if not F:continue
        _,w=np.unique(np.round(v,3),axis=0,return_inverse=True);w=w.reshape(-1);at=collections.defaultdict(list)
        for i,(q,n,u,m) in enumerate(F):
            for c in q:at[w[c[0]]].append(i)
        fn=np.array([f[1] for f in F]);fu=np.array([f[2] for f in F])
        for i,(q,n,u,m) in enumerate(F):
            ns=[]
            for c in q:
                I=np.array(at[w[c[0]]]);s=fn[I][fu[I]@u>=cr].sum(0);l=np.linalg.norm(s);ns.append(s/l if l>1e-9 else u)
            col=p['mats'][m].get('rgb',[1,1,1]) if m<len(p['mats']) else [1,1,1]
            for j in range(1,len(q)-1):
                T=[0,j,j+1];V.append([v[q[t][0]] for t in T]);N.append([ns[t] for t in T]);U.append([[q[t][1]*p['rep'][0]+p['off'][0],1-(q[t][2]*p['rep'][1]+p['off'][1])] for t in T]);rgb.append(float(np.mean(col)))
        an=[]
        for a in p['an']:
            if a['t'] not in('rotate','translate','spin'):continue
            s=extsig(k,a,p['name'])
            if not s:continue
            an.append(dict(t=a['t'][0],s=s[0],k=s[1],f=a['f'],o=a['o'],x=list(cy(a['ax'])),c=list(cy(a['c'])),i=sorted(a['i']) if a.get('i') else None,mn=a.get('min'),mx=a.get('max')))
        P.append(dict(name=p['name'],v=cy(np.array(V)),n=cy(np.array(N)),uv=np.array(U),tex=exttex(k,p['tex']),rgb=np.array(rgb),an=an,g=bool(re.search(r'(?i)glass|windshield$|^windows$|windshield1|windshield_moving|cockpitwindows|cabin.windows|window_black',p['name'])),m='p',src=p['tex']))
    return P
def exttex(k,t):
    if not t:return None
    b=os.path.basename(t).lower()[:-4];n=TEXOK.get(k,{}).get(b)
    if not n:return None
    key=k+'_'+b
    if key not in TEX:
        f=TX+n
        if not os.path.exists(f):os.system(f'git -C {A_}{EXT[k][0]} show HEAD:./Models/{b}.png > "{f}"')
        TEX[key]=lumtex(Image.open(f))
    return key
def parts(k):return extx(k) if k in EXT else own(k)
