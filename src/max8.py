# 737 MAX 8 aus dem 737-800-Modell: LEAP-1B-Gondeln mit Zackenrand, AT-Winglets, fülliger Heckkonus, vier Großbildschirme
import sys,copy,re,math,numpy as np
import export as X
from build import build,H
W=[1,1,1]
def mat(rgb):return dict(name='m',rgb=list(rgb),emis=[0,0,0],spec=[.5]*3,shi=[64],trans=[0.])
def part(name,v,faces,rgb=W,like=None,tex=None,uv=None,two=0,crease=50,A=None):
    d=dict(name=name,par=[],v=np.array(v,float),s=[(16|(32 if two else 0),0,[(i,*(uv or (0,0))) for i in f]) for f in faces],tex=tex,dir=H+'FGMEMBERS/737-800YV/Models',mats=[mat(rgb)],crease=crease,rep=(1,1),off=(0,0),an=[],file='max.ac',grp=[],A=A or [],gearpart=False);return d
def loft(rings,closed=True,cap0=False,cap1=False):
    n=len(rings[0]);v=[p for r in rings for p in r];f=[]
    for j in range(len(rings)-1):
        for i in range(n if closed else n-1):a=j*n+i;b=j*n+(i+1)%n;f+=[[a,b,b+n],[a,b+n,a+n]]
    if cap0:f+=[[0,i+1,i] for i in range(1,n-1)]
    if cap1:o=(len(rings)-1)*n;f+=[[o,o+i,o+i+1] for i in range(1,n-1)]
    return v,f
def outward(v,f,c):# Flächen nach außen drehen, bezogen auf Achse/Bezugspunkt
    v=np.array(v);o=[]
    for t in f:
        p=v[t];n=np.cross(p[1]-p[0],p[2]-p[0]);o.append(t if n@(p.mean(0)-c(p.mean(0)))>=0 else t[::-1])
    return o
def ring(x,r,cy,cz,n=72,ch=0,teeth=0,flat=.965,kr=0):
    o=[]
    for i in range(n):
        a=2*math.pi*i/n;s=math.sin(a);dx=dr=0
        if teeth:q=(a*teeth/2/math.pi)%1;w=1-abs(q*2-1);dx=ch*(w*w*(3-2*w)-.5);dr=-kr*w
        R=(r+dr)*(1 if s>=0 else 1-(1-flat)*s*s);o.append((x+dx,cy+R*math.cos(a),cz+R*s))
    return o
def engine(sd,fanA):
    cy=sd*4.89;cz=-1.1;P=[];ax=lambda p:np.array([p[0],cy,cz]);inn=lambda v,f:[t[::-1] for t in outward(v,f,ax)]
    L=[(-5.93,1.045),(-5.915,1.085),(-5.86,1.118),(-5.76,1.15)];v,f=loft([ring(x,r,cy,cz) for x,r in L]);P.append(part('chrome lip',v,outward(v,f,ax),(.86,.87,.89)))
    L=[(-5.93,1.045),(-5.92,1.0),(-5.87,.965),(-5.78,.94),(-5.7,.925)];v,f=loft([ring(x,r,cy,cz,flat=.98) for x,r in L]);P.append(part('chrome lipin',v,inn(v,f),(.8,.81,.83)))
    C=[(-5.76,1.15),(-5.55,1.19),(-5.25,1.222),(-4.9,1.24),(-4.5,1.243),(-4.1,1.232),(-3.72,1.205),(-3.4,1.165),(-3.12,1.12)];R=[ring(x,r,cy,cz) for x,r in C]+[ring(-2.98,1.092,cy,cz,ch=.1,teeth=18,kr=.008),ring(-2.84,1.06,cy,cz,ch=.24,teeth=18,kr=.02)]
    v,f=loft(R);P.append(part('nacelle',v,outward(v,f,ax),(.93,.94,.95)))
    v,f=loft([ring(-2.84,1.052,cy,cz,ch=.24,teeth=18,kr=.02),ring(-3.1,1.075,cy,cz,flat=.98),ring(-3.6,1.05,cy,cz,flat=1),ring(-4.4,.95,cy,cz,flat=1)]);P.append(part('duct nozzle',v,inn(v,f),(.34,.35,.37)))
    v,f=loft([ring(-5.7,.925,cy,cz,flat=.98),ring(-5.45,.905,cy,cz,flat=1),ring(-5.1,.9,cy,cz,flat=1),ring(-4.4,.93,cy,cz,flat=1)]);P.append(part('duct inlet',v,inn(v,f),(.52,.53,.55)))
    for x in(-4.9,-3.02):# Trennfugen der Haubenklappen
        rr=np.interp(x,[c[0] for c in C]+[-2.98],[c[1] for c in C]+[1.092]);v,f=loft([ring(x-.006,rr+.0022,cy,cz),ring(x+.006,rr+.0022,cy,cz)]);P.append(part('seam',v,outward(v,f,ax),(.2,.21,.22)))
    v,f=loft([ring(x,r,cy,cz,48,flat=1) for x,r in[(-4.4,.6),(-3.6,.7),(-3.0,.69),(-2.4,.62),(-1.85,.52),(-1.45,.445),(-1.38,.43)]]);P.append(part('engcore',v,outward(v,f,ax),(.62,.6,.57)))
    v,f=loft([ring(x,r,cy,cz,48,flat=1) for x,r in[(-1.38,.425),(-1.7,.46),(-2.1,.5)]]);P.append(part('tailpipe in',v,inn(v,f),(.2,.18,.17)))
    v,f=loft([ring(x,r,cy,cz,36,flat=1) for x,r in[(-2.1,.36),(-1.6,.32),(-1.25,.235),(-.95,.13),(-.78,.05),(-.75,.004)]]);P.append(part('tailpipe plug',v,outward(v,f,ax),(.42,.39,.37)))
    v,f=loft([ring(-2.1,r,cy,cz,36,flat=1) for r in(.52,.34)]);P.append(part('duct back',v,f,(.05,.05,.05),two=1))
    v,f=loft([ring(-4.4,r,cy,cz,48,flat=1) for r in(.98,.55)]);P.append(part('duct fanback',v,f,(.07,.075,.08),two=1))
    v=[];f=[]# Leitschaufeln
    for i in range(44):
        a=2*math.pi*i/44;b=a+.07;n=len(v);v+=[(-4.62,cy+.56*math.cos(a),cz+.56*math.sin(a)),(-4.62,cy+.93*math.cos(a),cz+.93*math.sin(a)),(-4.42,cy+.93*math.cos(b),cz+.93*math.sin(b)),(-4.42,cy+.56*math.cos(b),cz+.56*math.sin(b))];f.append([n,n+1,n+2,n+3])
    P.append(part('duct ogv',v,f,(.4,.41,.43),two=1))
    # 18 breite, gepfeilte Verbundschaufeln mit Metallvorderkante
    A=copy.deepcopy(fanA);sg=1
    for a in A:a['c']=np.array([-4.95,cy,cz]);sg=np.sign(a['f'])*np.sign(a['ax'][0])
    v=[];f=[];vl=[];fl=[];NR=12;NC=6
    for b in range(18):
        t0=2*math.pi*b/18;o=len(v)
        for i in range(NR+1):
            h=i/NR;r=.27+(.893-.27)*h;st=math.radians(18+46*h**.9);c=.30+.13*math.sin(min(1,h*1.15)*math.pi*.62);xm=-4.97+.05*math.sin(h*math.pi*1.3)-(.07*max(0,h-.6)/.4)**1*-1;sw=.12*h*h-.10*h
            for j in range(NC+1):
                q=j/NC-.5;cam=.045*(1-4*q*q);x=xm+q*c*math.cos(st)+cam*math.sin(st);w=sg*(q*c*math.sin(st)-cam*math.cos(st));a=t0+w/r+sg*sw;v.append((x,cy+r*math.cos(a),cz+r*math.sin(a)))
        for i in range(NR):
            for j in range(NC):a=o+i*(NC+1)+j;(fl if j==0 else f).append([a,a+1,a+NC+2,a+NC+1])
    P.append(part('fan',v,f,(.1,.105,.115),two=1,A=copy.deepcopy(A),crease=80));P.append(part('fan_1',v,fl,(.62,.63,.65),two=1,A=copy.deepcopy(A),crease=80))
    v,f=loft([ring(x,r,cy,cz,40,flat=1) for x,r in[(-5.42,.004),(-5.4,.05),(-5.34,.105),(-5.24,.175),(-5.12,.235),(-5.0,.275),(-4.8,.29)]]);P.append(part('Spinner',v,outward(v,f,ax),(.13,.135,.145),A=copy.deepcopy(A)))
    v=[];f=[]# weiße Spirale
    for i in range(31):
        t=i/30;x=-5.4+.3*t;r=np.interp(x,[-5.42,-5.4,-5.34,-5.24,-5.12,-5.0],[.004,.05,.105,.175,.235,.275])+.004;a=t*4.6;w=.012+.03*t
        for s in(-1,1):v.append((x+s*w*.35,cy+r*math.cos(a+s*w/r*.6),cz+r*math.sin(a+s*w/r*.6)))
    P.append(part('fan_1sp',v,[[2*i,2*i+1,2*i+3,2*i+2] for i in range(30)],(.95,.95,.95),two=1,A=copy.deepcopy(A)))
    # Pylon
    S=[(-4.75,.09,.12,.02),(-4.2,.04,.24,.13),(-3.5,-.08,.29,.18),(-2.8,-.2,.24,.2),(-2.1,-.42,.05,.2),(-1.4,-.62,-.2,.18),(-.7,-.66,-.4,.13),(-.05,-.56,-.45,.03)];Rr=[]
    for x,zb,zt,w in S:
        n=16;zc=(zb+zt)/2;hh=(zt-zb)/2;Rr.append([(x,cy+w*np.sign(math.cos(a))*abs(math.cos(a))**.55,zc+hh*np.sign(math.sin(a))*abs(math.sin(a))**.55) for a in[2*math.pi*i/n for i in range(n)]])
    v,f=loft(Rr,cap0=True,cap1=True);P.append(part('pylon',v,outward(v,f,lambda p:np.array([p[0],cy,np.interp(p[0],[s[0] for s in S],[(s[1]+s[2])/2 for s in S])])),(.9,.91,.92)))
    # Wirbelblech an der Innenseite
    a=math.radians(38);y0=cy-sd*1.2*math.cos(a);z0=cz+1.2*math.sin(a);v=[(-5.1,y0,z0),(-4.2,y0,z0),(-4.2,y0-sd*.27,z0+.2),(-4.55,y0-sd*.25,z0+.185)];P.append(part('chine',v,[[0,1,2,3]],(.88,.89,.9),two=1));return P
def winglet(sd,uv):
    # AT-Winglet: gerade Kanten, oberes Blatt steil, unteres schräg nach außen, beide mit nach hinten gepfeilter Spitze.
    # Gesamthöhe 2,92 m, oberes Blatt 2,51 m lang, unteres 1,37 m; Flügelspanne 35,92 m
    q=[];M=16
    for i in range(M+1):q.append((.5+.5*math.cos(math.pi*i/M),1))
    for i in range(1,M):q.append((.5-.5*math.cos(math.pi*i/M),-1))
    T=lambda c:5*(.2969*math.sqrt(max(c,0))-.126*c-.3516*c*c+.2843*c**3-.1036*c**4)
    def blade(S,nk,up,sub):
        S=np.array(S,float);R=[];C=[];K=[]# bis nk weich gebogen, danach gerade Kanten
        from scipy.interpolate import PchipInterpolator as PC
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(S[:,1:3],axis=0),axis=1))];f=[PC(s,S[:,k]) for k in range(4)];u=np.unique(np.r_[np.linspace(0,s[nk],sub),s[nk:],np.linspace(s[-2],s[-1],5)])
        for w in u:
            if w<=s[nk] or w>=s[-2]:p=[float(g(w)) for g in f]
            else:p=[float(np.interp(w,s,S[:,k])) for k in range(4)]
            d=np.array([float(g(min(w+.01,s[-1]))-g(max(w-.01,0))) for g in f[1:3]]);d/=np.linalg.norm(d);x,y,z,c=p;th=(.122-.036*min(1,w/s[-1]*1.4)) if up else .085;R.append([(x+c*a,sd*(y-d[1]*c*th*T(a)*b),z+d[0]*c*th*T(a)*b) for a,b in q]);C.append((y,z))
        v,F=loft(R,cap1=True);v=np.array(v);c=v.mean(0);vol=sum(np.dot(v[t[0]]-c,np.cross(v[t[1]]-c,v[t[2]]-c)) for t in F);o=F if vol>0 else [t[::-1] for t in F]
        return v,o
    # Ansatz exakt am Flügelende: Tiefe 1,14 m bei y=16,85; Vorderkante oben rund 36°, Hinterkante rund 21° gepfeilt
    U=[(3.5,16.80,1.088,1.15),(3.565,16.98,1.10,1.13),(3.665,17.13,1.15,1.10),(3.8,17.25,1.25,1.06),(3.95,17.335,1.39,1.01),(5.02,17.83,2.86,.53),(5.2,17.905,3.03,.41),(5.52,17.96,3.17,.07)]
    D=[(3.74,16.93,1.075,.9),(3.79,17.0,1.03,.87),(3.87,17.09,.955,.83),(4.56,17.58,.49,.44),(4.7,17.67,.40,.33),(4.99,17.75,.30,.05)]
    o=[]
    for n,S,nk,up,sub in(('winglet up',U,4,1,16),('winglet dn',D,2,0,6)):v,f=blade(S,nk,up,sub);o.append(part(n,v,f,tex='737-800.png',uv=uv,crease=38))
    return o
def ext():
    X.p_['pit']=0;ps=build('b738');fan={np.sign(p['v'].mean(0)[1]):p['A'] for p in ps if p['name']=='fan'}
    fu=[p for p in ps if p['name']=='fuselage'][0];i=np.argmin(abs(fu['v'][:,0]+2)+abs(fu['v'][:,1])+abs(fu['v'][:,2]-2.5));uv=[r[1:] for s in fu['s'] for r in s[2] if r[0]==i][0]
    ps=[p for p in ps if not re.search(r'^(ductinner|engcore|engnose|fan$|fan_1|[lr]reverserib|[lr]?reverser|tailpipe|fwdpylon|[lr]hwinglet)',p['name']) and not(p['file'] in('LWing.ac','RWing.ac') and 3.6<abs(p['v'].mean(0)[1])<6 and p['v'].mean(0)[2]<-.7 and p['v'].mean(0)[0]<-1)]
    for p in ps:# Heckkonus: runder und fülliger
        if p['name'] in('fuselage','apuexht'):
            v=p['v']=p['v'].copy();t=np.clip((v[:,0]-14.8)/3.5,0,1);k=1+.32*t*t*(3-2*t)*np.clip((18.6-v[:,0])/.9,.35,1);zc=1.45;below=v[:,2]<2.3;q=np.where(below,k,1);v[:,1]*=q;v[:,2]=np.where(below,zc+(v[:,2]-zc)*q,v[:,2]);v[:,0]+=.06*t
    for sd in(-1,1):ps+=engine(sd,fan[sd])+winglet(sd,uv)
    X.main('b738',ps,'b38m')
def pit():
    import pit as PT;src=open('pit.py').read()
    X.p_['pit']=1;keep={}
    orig=X.main
    def cap(k,o,out,rad):
        sc=[p for p in o if p['scr']];Y=[(p['scr'],p['v'].min(0),p['v'].max(0)) for p in sc]
        for y in Y:print(y[0],y[1].round(3),y[2].round(3))
        o=[p for p in o if not p['scr']];pf=[y for y in Y if y[0]=='pfd'];nd=[y for y in Y if y[0]=='nd'];pl=min(pf,key=lambda y:y[1][1]);pr=max(pf,key=lambda y:y[2][1]);z0,z1=pl[1][2]-.004,pl[2][2]+.004;x0,x1=pl[2][0],pl[1][0]
        lo=pl[1][1]-.01;hi=pr[2][1]+.01;w=(hi-lo)/4;# x am unteren und oberen Rand der Tafel
        P=pl[1:];xb=max(y[2][0] for y in Y if y[0] in('pfd','nd'));xt=min(y[1][0] for y in Y if y[0] in('pfd','nd'));e=.016;print('Tafel',lo,hi,z0,z1,xb,xt)
        def quad(n,a,b,za,zb,d,rgb,scr=None):
            f=lambda z:xb+(xt-xb)*(z-z0)/(z1-z0)+d;v=[(f(za),a,za),(f(za),b,za),(f(zb),b,zb),(f(zb),a,zb)];p=part(n,v,[[0,1,2,3]],rgb,two=1);p['scr']=scr;p['A']=[];return p
        names=[('mfd','pfd'),('nd','eng'),('sys','nd'),('pfd','mfd')]
        for i,(l,r) in enumerate(names):
            a=lo+i*w+.006;b=lo+(i+1)*w-.006;o.append(quad(f'rahmen{i}',a-.004,b+.004,z0-.012,z1+.012,.012,(.13,.135,.14)));o.append(quad(f'glas{i}',a+.008,b-.008,z0-.002,z1+.002,.0145,(.01,.01,.012)));m=(a+b)/2;h=z1-z0;hw=min((b-a)/2-.01,h);o.append(quad(f'l{i}',m-hw,m-.002,z0+(h-hw)/2,z1-(h-hw)/2,.017,W,l));o.append(quad(f'r{i}',m+.002,m+hw,z0+(h-hw)/2,z1-(h-hw)/2,.017,W,r))
        orig(k,o,'b38m_pit',rad)
    PT.X.main=cap;PT.run('b738');PT.X.main=orig
if __name__=='__main__':{'ext':ext,'pit':pit}[sys.argv[1]]()
