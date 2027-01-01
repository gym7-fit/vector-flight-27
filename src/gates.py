# Standplätze mit Fluggastbrücke: richtet Standlinie, Haltepunkt und Brückendrehpunkt an den echten Gebäude- und Brückenmodellen aus.
# Eingang: raw/airp/*.raw, raw/navp/nav.json, raw/sfo/obj.bin; Ausgang: gates.js (Tabelle GTAB) in die Arbeitskopie
import sys,re,os,cv2;sys.path.insert(0,'/home/claude/w/gates/tool')
from pk import *
import sf
from scipy.optimize import linear_sum_assignment as LSA
MOV=re.compile('jetway-movable|^jetway$|jetway-737|EDDM_jetway',re.I)
# Typen: Nase vor Tür L1, Halbspannweite, Rumpfende hinter L1, Flügel (Wurzel vorn, Spitze vorn, Spitze hinten hinter L1), Rumpfhalbmesser
TYP=[('n',5.1,18,33,(5,18,21)),('a21n',5.1,18,39.5,(10,23,26)),('b789',6.4,30.1,56,(11,35,39)),('b744',9.5,32.3,61,(9,36,40)),('a388',6.5,39.9,66,(10,41,47))]
Q=.5
def rot(h):f=np.array([math.sin(h),-math.cos(h)]);return np.array([-f[1],f[0]]),f   # u rechts, v vorn
def patch(T,O,r,f,skip=None):
    # Gebäude über 3,4 m im Standsystem: u -60..60, v -80..70
    c=T.mean(1);d=c[:,[0,2]]-O;T=T[(np.abs(d).max(1)<130)];I=np.zeros((300,240),np.uint8)
    if len(T):
        p=T[:,:,[0,2]]-O;u=p@r;v=p@f;X=np.round(np.stack([(u+60)/Q,(v+80)/Q],-1)*8).astype(np.int32)
        for t,y in zip(X,T[:,:,1].max(1)):
            if y>3.4:cv2.fillConvexPoly(I,t,1,cv2.LINE_8,3)
    return I
at=lambda I,u,v:I[np.clip(((v+80)/Q).astype(int),0,299),np.clip(((u+60)/Q).astype(int),0,239)]
def seg(I,a,b,w=1.9,s=2.5,e=0):
    a,b=np.array(a),np.array(b);L=np.linalg.norm(b-a);d=(b-a)/L;n=np.array([-d[1],d[0]]);t=np.arange(s,L-e,.5)
    for o in(-w,0,w):
        q=a+d*t[:,None]+n*o
        if at(I,q[:,0],q[:,1]).any():return False
    return True
def run(k):
    if k=='KSFO':la,lo=sf.LA,sf.LO;S1=1;B=sf.sft();cand=[];H=sf.CRS;loc=lambda b,l:sf.tl(b,l)
    else:
        h,T=load(k);la,lo=h['lat'],h['lon'];S1=sc(la,lo);H=0;loc=lambda b,l:ll2w(b,l,la,lo)/S1;cand=[];B=[]
        for i,o in enumerate(h['obj']):
            t=tris(h,T,i)
            if not len(t):continue
            if MOV.search(o['n']):
                c=dict(i=i,t=t)
                if o['n'].startswith('EDDM'):
                    q=t[t[:,:,1].min(1)>-.05].reshape(-1,3);m=t.reshape(-1,3).min(0);c['R']=np.array([m[0]+15.6,m[2]+5.9]);c['W']=c['R']+[3,-.4];c['own']=1
                else:
                    c['R']=np.array([o['x'],o['z']]);hi=t[t[:,:,1].min(1)>3].reshape(-1,3)[:,[0,2]];e=hi.mean(0)-c['R'];e/=np.linalg.norm(e);c['W']=c['R']-e*1.9;c['ax']=e
                    l=t[t[:,:,1].max(1)<.1].reshape(-1,3)[:,[0,2]]
                    if 'movable' in o['n'] and len(l)>=12:
                        d=l@e;far=l[d>d.max()-.4].mean(0);g=(far-c['R'])-((far-c['R'])@e)*e   # Querversatz der aufgemalten Linie
                        near=l[d<d.min()+.3].mean(0);c['T']=near;c['h']=math.atan2(-(far-near)[0],(far-near)[1])
                    elif 'movable' not in o['n']:   # gleiche Bauform ohne aufgemalte Linie: Kopföffnung zeigt zur Standlinie
                        n=np.array([-e[1],e[0]]);hd=hi[(hi-c['R'])@e>17.5]-c['R'];g=(hd@n);g=n*(1 if abs(g.max())>abs(g.min()) else -1);c['T']=c['R']+e*16.5+g*11.3;c['h']=math.atan2(-e[0],e[1]);c['far']=1
                cand.append(c)
            elif k=='EDDM' and o['n'] in('EDDM_terminal1','EDDM_terminal2'):
                from comp import comps
                l=comps(t)
                for j in range(l.max()+1):
                    q=t[l==j];m,M=q.reshape(-1,3).min(0),q.reshape(-1,3).max(0);z=M-m
                    if o['n'][-1]=='1' and abs(z[0]-47)<1.5 and abs(z[2]-29.7)<1.5:cand.append(dict(t=q,R=np.array([m[0]+18.4,m[2]+10]),W=np.array([m[0]+21.5,m[2]+8.6]),tip=np.array([m[0]+.5,m[2]+29]),own=1));B.append(q[q.mean(1)[:,0]>m[0]+19])
                    elif o['n'][-1]=='2' and m[1]<-.5 and M[1]<7.2 and 8<z[0]<30 and 8<z[2]<30:cand.append(dict(sec=int(z[2]>16),t=q,R=np.array([m[0]+1.5,M[2]-1.5]),W=np.array([m[0]-1.2,M[2]-.9]),tip=np.array([M[0]-.5,m[2]+.5]),own=1,z=z))
                    else:B.append(q)
            else:B.append(t)
        B=np.concatenate(B)
    st=[q for q in NAV[k] if q[5] in(0,1)];P=[loc(q[1],q[2]) for q in st];HD=[math.radians(q[3])-H for q in st];out=[];used=[];N=len(st)
    # 1. vorhandene Brücken den Plätzen zuordnen
    C=np.full((N,max(len(cand),1)),1e3)
    for i in range(N):
        if st[i][5]:continue
        r,f=rot(HD[i])
        for j,c in enumerate(cand):
            if c.get('sec'):continue
            if 'T' in c:
                m=c['T']-rot(c['h'])[1]*13;d=np.linalg.norm(P[i]-m);a=abs((HD[i]-c['h']+math.pi)%(2*math.pi)-math.pi)
                if d<(64 if c.get('far') else 48) and a<1.1:C[i,j]=d+20*a
            else:
                d=c['R']-P[i]-f*11.35;u,v=d@r,d@f
                if -34<u<-4 and -9<v<33:C[i,j]=abs(u+13)+abs(v-12)*.6
    A=dict()
    if cand:
        for i,j in zip(*LSA(C)):
            if C[i,j]<900:A[i]=j
    rest=[j for j in range(len(cand)) if j not in A.values()]
    gid=lambda c:-1 if 'i' not in c else c['i']
    for i in range(N):
        q=st[i];hd=HD[i];c=cand[A[i]] if i in A else None
        D0=None
        if c and 'T' in c:hd=c['h'];D0=c['T'].copy()
        r,f=rot(hd)
        if D0 is None:D0=P[i]+f*11.35
        near=[x for j,x in enumerate(cand) if 'T' in x and j in A.values() and np.linalg.norm(x['T']-D0)<30] if c is None else []
        if near and not q[5]:out.append(([q[0],0],D0,hd,None,None,None,None,0));continue
        nowall=c is None and k in('EDDV','EDDH','EDDN','EDDS','EDDW','EDDE','EDFH') or c is None and any(np.linalg.norm(x['R']-D0)<46 for x in cand)
        oth=[x['t'] for j,x in enumerate(cand) if x is not c and np.linalg.norm(x['R']-D0)<140]
        I=patch(B,D0,r,f);J=np.maximum(I,patch(np.concatenate(oth),D0,r,f)) if oth else I
        # 2. Nase frei: erster Widerstand auf der Mittellinie
        vv=np.arange(-45,60,.5);F=60.
        for v in vv:
            if at(I,np.array([-2.5,0,2.5]),np.full(3,v)).any():F=v;break
        mv=0
        if F<10.6:
            mv=10.6-F
            if mv>34:continue
            D0=D0-f*mv;I=patch(B,D0,r,f);J=np.maximum(I,patch(np.concatenate(oth),D0,r,f)) if oth else I;F=10.6
        loc2=lambda p:np.array([(p-D0)@r,(p-D0)@f]);R=W=R2=W2=None;door=np.array([-2.3,0]);hide=None
        if c:
            R,W=loc2(c['R']),loc2(c['W']);L=np.linalg.norm(R-door)
            # Abstand Nase-Gebäude lässt Spielraum: Haltepunkt so schieben, dass die Brücke gut steht
            if 'T' not in c:
                best=None
                for s in np.arange(-14,min(14,F-10.6)+.1,1):
                    a=R-[0,s]-door;LL=math.hypot(*a);b=math.atan2(a[1],-a[0])
                    if LL<11.5 or a[0]>-4.5:continue
                    w=abs(LL-19)*.5+abs(s)*.25+(0 if -.1<b<1.15 else 8)
                    if best is None or w<best[0]:best=(w,s)
                if best and best[1]:s=best[1];D0=D0+f*s;F-=s;R=R-[0,s];W=W-[0,s];I=patch(B,D0,r,f);J=np.maximum(I,patch(np.concatenate(oth),D0,r,f)) if oth else I
            L=np.linalg.norm(R-door)
            if not(9<L<46) or R[0]>-3.5:R=W=None
            hide=dict(o=c['i']) if 'i' in c else dict(c=[*np.round(loc2(c['R']),1),*np.round(loc2(c['tip']),1)])
        if R is None and F<60 and not q[5] and not nowall:
            # 3. Drehpunkt an der Gebäudekante suchen
            G=cv2.blur(I.astype(np.float32),(9,9));gy,gx=np.gradient(G);E=I-cv2.erode(I,np.ones((3,3),np.uint8));ys,xs=np.nonzero(E);best=None
            for y,x in zip(ys,xs):
                u,v=x*Q-60+Q/2,y*Q-80+Q/2
                if not(-40<u<-6.5 and -4<v<34):continue
                n=-np.array([gx[y,x],gy[y,x]]);l=np.linalg.norm(n)
                if l<1e-4:continue
                n/=l;w=np.array([u,v]);p=w+n*2.7;a=p-door;L=np.linalg.norm(a)
                if L<12.5 or L>40 or p[0]>-6.2:continue
                b=math.atan2(a[1],-a[0])
                if b<-.35 or b>1.25:continue
                if (-a/L)@n<.1 or not seg(I,p,door,1.9,.5,2.5):continue
                if any(np.linalg.norm(D0+r*p[0]+f*p[1]-z)<5.5 and np.linalg.norm(D0-y)>20 for z,y in used):continue
                sco=abs(L-20)*.5+abs(b-.6)*5+(1-(-a/L)@n)*6
                if best is None or sco<best[0]:best=(sco,w,p)
            if best:W,R=best[1],best[2]
        # 4. zweite Brücke für Großraum (L2, Oberdeck): vorhandener zweiter Arm oder Gebäudekante
        if R is not None:
            used.append((D0+r*R[0]+f*R[1],D0))
            for j in rest:
                x=cand[j];p=loc2(x['R'])
                if x.get('sec') and np.linalg.norm(p-R)<9 and p[0]<-5 and 'tip' in x and np.linalg.norm(p-R)>.5:R2,W2=p,loc2(x['W']);rest.remove(j);hide.setdefault('c',[]);hide['c']+=[*np.round(loc2(x['R']),1),*np.round(loc2(x['tip']),1)];break
            if F<60 and R2 is None:
                G=cv2.blur(I.astype(np.float32),(9,9));gy,gx=np.gradient(G);E=I-cv2.erode(I,np.ones((3,3),np.uint8));ys,xs=np.nonzero(E);best=None;d2=np.array([-3.2,-11.])
                crs=lambda a,b:a[0]*b[1]-a[1]*b[0]
                for y,x in zip(ys,xs):
                    u,v=x*Q-60+Q/2,y*Q-80+Q/2
                    if not(-46<u<-9 and -12<v<34):continue
                    n=-np.array([gx[y,x],gy[y,x]]);l=np.linalg.norm(n)
                    if l<1e-4:continue
                    n/=l;p=np.array([u,v])+n*2.7;a=p-d2;L=np.linalg.norm(a);g=np.linalg.norm(p-R)
                    if g<5.6 or L<14 or L>46:continue
                    pw=D0+r*p[0]+f*p[1]
                    if any(np.linalg.norm(x['R']-pw)<6.5 for x in cand) or any(np.linalg.norm(z-pw)<5.5 and np.linalg.norm(y-D0)>20 for z,y in used):continue
                    b=math.atan2(a[1],-a[0])
                    if b<-.1 or b>1.2 or (-a/L)@n<.1:continue
                    # Abstand der beiden Tunnel
                    t=np.linspace(0,1,25)[:,None];A1=R+(door-R)*t;A2=p+(d2-p)*t;dm=np.linalg.norm(A1[:,None]-A2[None],axis=2).min()
                    if dm<5 or not seg(I,p,d2,1.9,.5,2.5):continue
                    sco=abs(L-24)*.4+abs(b-.6)*4+(1-(-a/L)@n)*5+max(0,7-g)*2
                    if best is None or sco<best[0]:best=(sco,np.array([u,v]),p)
                if best:W2,R2=best[1],best[2]
        # 5. welche Typen passen (Rumpf und Tragflächen gegen Gebäude und Nachbarbrücken)
        fit=0
        for b,(n,no,hb,tl,(w0,w1,w2)) in enumerate(TYP):
            s=max(0,no+4.6-F);M=np.zeros_like(J);g=lambda u,v:[int((u+60)/Q),int((v-s+80)/Q)];fu=3.6 if b>1 else 2.4
            cv2.fillPoly(M,[np.array([g(-fu,no),g(fu,no),g(fu,-tl),g(-fu,-tl)])],1)
            for e in(-1,1):cv2.fillPoly(M,[np.array([g(0,-w0),g(e*(hb+2.5),-w1),g(e*(hb+2.5),-w2),g(0,-w2)])],1)
            if not (M&J).any():fit|=1<<b
        if R is None and not mv and not(c and 'T' in c) and fit==31:continue
        p0=D0 if k=='KSFO' else D0*S1
        if k=='KSFO':c_,s_=math.cos(sf.CRS),math.sin(sf.CRS);x,z=p0;e=x*c_-z*s_;n_=-x*s_-z*c_;bl=w2ll(e,-n_,la,lo)
        else:bl=w2ll(p0[0],p0[1],la,lo)
        rec=[q[0],round(bl[0],7),round(bl[1],7),round(math.degrees(hd+H)%360,1),round(min(F,60),1),fit]
        if R is not None:rec+=[[*np.round(R,1).tolist(),*np.round(W,1).tolist()]];rec+=[[*np.round(R2,1).tolist(),*np.round(W2,1).tolist()] if R2 is not None else 0];rec+=[hide.get('o',-1) if hide else -1];rec+=[hide['c']] if hide and 'c' in hide else []
        out.append((rec,D0,hd,R,W,R2,W2,F))
    # übrige Brücken ohne Platz: nur geparkt in der Bauart des Flughafens
    for j in rest:
        x=cand[j];tip=x['tip'] if 'tip' in x else x['R']+x['ax']*19 if 'ax' in x else x['R']+np.array([-14.5,11.]);e=tip-x['R'];L=np.linalg.norm(e);e=e/L;hd=math.atan2(e[0],-e[1]);p0=x['R']*S1;bl=w2ll(p0[0],p0[1],la,lo);ri,fo=rot(hd);w=x['W']-x['R']
        out.append((['',round(bl[0],7),round(bl[1],7),round(math.degrees(hd)%360,1),0,0,[0,0,round(float(w@ri),1),round(float(w@fo),1)],round(float(L),1),x.get('i',-1)]+([[0,0,0,round(float(L),1)]] if 'tip' in x else []),x['R'],hd,None,None,None,None,0))
    print(k,'Plätze',N,'Modelle',len(cand),'zugeordnet',len(A),'übrig',len(rest),'mit Brücke',sum(1 for o in out if o[3] is not None),'zwei',sum(1 for o in out if o[5] is not None),'geändert',len(out),'A380',sum(1 for o in out if o[3] is not None and o[0][5]&16),'B789',sum(1 for o in out if o[3] is not None and o[0][5]&4))
    return out,B,cand
if __name__=='__main__':
    K=[a for a in sys.argv[1:] if len(a)==4] or ['EDDS','EDDM','EDDN','EDDW','EDDH','EDDF','EDDV','EDDL','EDDK','EDDC','EDDE','EDFH','EDDP','KSFO'];tab={}
    for k in K:
        out,B,cand=run(k);tab[k]=[o[0] for o in out]
        import pickle;pickle.dump((out,B,cand),open(f'/home/claude/w/gates/tool/{k}.pkl','wb'))
    cl=lambda v:int(v) if isinstance(v,float) and v==int(v) else v
    def cln(x):return [cln(v) for v in x] if isinstance(x,list) else float(x) if isinstance(x,np.floating) else cl(x)
    if len(sys.argv)<2:
        s="'use strict';\n// Erzeugt von conv/gates.py: [Platz, Breite, Länge der Tür L1 auf der Standlinie, Kurs, freie Strecke voraus, passende Typen, Brücke [Drehpunkt u v, Gebäude u v], zweite Brücke, Modellnummer, Ausblendstreifen]\nconst GTAB="+json.dumps(cln(json.loads(json.dumps(tab,default=float))),ensure_ascii=False,separators=(',',':'))+';\n'
        open(os.environ.get('SIM','/home/claude/w/gates/sim')+'/gates.js','w').write(s);print(len(s))
