# flx.py-Teile -> Atlas + drei Detailstufen + Bewegungstabelle.  python3 flxbake.py [Muster …] schreibt raw/ai/flx_<k>.npz/.webp/.json
import sys,warnings;warnings.filterwarnings('ignore');sys.path.insert(0,'/home/claude/conv')
from flx import *
import numpy as np,numba as nb
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
import ctypes,meshoptimizer.simplifier as ms
from PIL import ImageDraw
OUT=R_+'ai/';META=json.load(open(OUT+'fleet.json'))
AW,AH=2048,1024;REG=dict(F=(0,0,2048,296),Wt=(0,296,1024,440),Wb=(1024,296,1024,440),V=(0,736,680,288),H=(680,736,560,288),N=(1240,736,480,288))
# Materialnummern
F,V,W,H,N,FLAT,DARK,MET,GEAR,TYRE,HUB,FAN,GLASS,HOT,PROP,LIP=range(16)
SG=['','gear','flap','slat','spoil','rev','ailL','ailR','elev','rud','fan','roll']
BASE=dict(gear=1,comp=.01)
@nb.njit(cache=True)
def zb(P,zbuf,g):
    Hh,Ww=zbuf.shape
    for t in range(len(P)):
        x0,y0,z0=P[t,0];x1,y1,z1=P[t,1];x2,y2,z2=P[t,2];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(d)<1e-9:continue
        a=max(0,int(min(x0,x1,x2)-.5));b=min(Ww-1,int(max(x0,x1,x2)+.5));c=max(0,int(min(y0,y1,y2)-.5));e=min(Hh-1,int(max(y0,y1,y2)+.5))
        for j in range(c,e+1):
            for i in range(a,b+1):
                u=((y1-y2)*(i+.5-x2)+(x2-x1)*(j+.5-y2))/d;v=((y2-y0)*(i+.5-x2)+(x0-x2)*(j+.5-y2))/d;w=1-u-v
                if u>=-1e-3 and v>=-1e-3 and w>=-1e-3:
                    z=u*z0+v*z1+w*z2
                    if z<zbuf[j,i]:zbuf[j,i]=z
@nb.njit(cache=True)
def tx_(P,UV,val,tid,tex,off,wh,zbuf,img):
    Hh,Ww=zbuf.shape
    for t in range(len(P)):
        x0,y0,z0=P[t,0];x1,y1,z1=P[t,1];x2,y2,z2=P[t,2];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(d)<1e-9:continue
        a=max(0,int(min(x0,x1,x2)-.5));b=min(Ww-1,int(max(x0,x1,x2)+.5));c=max(0,int(min(y0,y1,y2)-.5));e=min(Hh-1,int(max(y0,y1,y2)+.5))
        for j in range(c,e+1):
            for i in range(a,b+1):
                u=((y1-y2)*(i+.5-x2)+(x2-x1)*(j+.5-y2))/d;v=((y2-y0)*(i+.5-x2)+(x0-x2)*(j+.5-y2))/d;w=1-u-v
                if u>=-1e-3 and v>=-1e-3 and w>=-1e-3:
                    z=u*z0+v*z1+w*z2
                    if z<zbuf[j,i]:
                        zbuf[j,i]=z;q=tid[t]
                        if q<0:img[j,i]=val[t]
                        else:
                            U=u*UV[t,0,0]+v*UV[t,1,0]+w*UV[t,2,0];X=u*UV[t,0,1]+v*UV[t,1,1]+w*UV[t,2,1];Wt,Ht=wh[q];U-=np.floor(U);X-=np.floor(X)
                            img[j,i]=tex[off[q]+min(int(X*Ht),Ht-1)*Wt+min(int(U*Wt),Wt-1)]
def dirs(n):
    i=np.arange(n)+.5;y=1-2*i/n;q=np.sqrt(1-y*y);t=i*2.399963;return np.stack([np.cos(t)*q,y,np.sin(t)*q],1)
def fr(d):
    u=np.cross(d,[0,1,.013]);u/=np.linalg.norm(u);return u,np.cross(d,u)
def visAO(T,Q=None,QN=None,nd=72,g=.05):
    """Sichtbarkeit je Dreieck (ohne Q) oder Umgebungslicht je Punkt"""
    c=T.mean(1);S=np.stack([c]+[c*.25+T[:,i]*.75 for i in range(3)],1).reshape(-1,3);vis=np.zeros(len(S));bk=np.zeros(len(T));nf=facen(T)[0];A=0 if Q is None else np.zeros(len(Q));B=0 if Q is None else np.zeros(len(Q))
    for d in dirs(nd):
        u,w=fr(d);E=np.stack([T@u/g,T@w/g,T@d],2);o=E.reshape(-1,3).min(0);E[...,0]-=o[0];E[...,1]-=o[1];m=E.reshape(-1,3).max(0);z=np.full((int(m[1])+3,int(m[0])+3),1e9);zb(E,z,g)
        if Q is None:
            i=((S@u/g-o[0])).astype(int);j=((S@w/g-o[1])).astype(int);h=(S@d)<z[j,i]+.03;vis+=h;bk+=h.reshape(-1,4).sum(1)*(nf@d)
        else:
            k=-(QN@d);ok=k>.05;q=Q[ok]+QN[ok]*.07;i=np.clip((q@u/g-o[0]).astype(int),0,z.shape[1]-1);j=np.clip((q@w/g-o[1]).astype(int),0,z.shape[0]-1);s=k[ok]*(1. if d[1]<0 else .45);B[ok]+=k[ok]*(1. if d[1]<0 else .45);A[ok]+=s*((q@d)<z[j,i]+.02)
    return (vis.reshape(-1,4).sum(1),bk) if Q is None else A/np.maximum(B,1e-6)
def weld(v,g=.0025):
    K=np.round(v.reshape(-1,3)/g).astype(np.int64);_,ix,inv=np.unique(K,axis=0,return_index=True,return_inverse=True);return v.reshape(-1,3)[ix],inv.reshape(-1,3)
def comps(F_,n):return connected_components(coo_matrix((np.ones(len(F_)*2),(np.r_[F_[:,0],F_[:,1]],np.r_[F_[:,1],F_[:,2]])),shape=(n,n)),directed=False)[1][F_[:,0]]
def screw(M):
    """Starrkörper -> Achse, Winkel, Drehpunkt, Schub"""
    R=M[:3,:3];T=M[:3,3];a=math.acos(max(-1,min(1,(np.trace(R)-1)/2)))
    if a<math.radians(.4):return [0,0,1],0.,[0,0,0],list(T)
    if a>3.1:w,vv=np.linalg.eigh((R+R.T)/2);x=vv[:,2]
    else:x=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])/(2*math.sin(a));x/=np.linalg.norm(x)
    p=x*(x@T);c=np.linalg.lstsq(np.eye(3)-R,T-p,rcond=1e-4)[0];return list(x),a,list(c),list(p)
def lathe(x,y,z,pr,ax,n,ph=0):
    """Drehkörper: pr=[(Achslage, Radius, Material)]"""
    P=[];I=[];t=np.linspace(0,2*np.pi,n,endpoint=False)+ph;rg=[]
    for a,r,_ in pr:
        q=np.stack([np.full(n,a),np.cos(t)*r,np.sin(t)*r],1) if ax=='x' else np.stack([np.sin(t)*r,np.cos(t)*r,np.full(n,a)],1);rg.append(q+[x,y,z])
    for i in range(len(pr)-1):
        for j in range(n):
            k=(j+1)%n;a,b,c,d=rg[i][j],rg[i][k],rg[i+1][j],rg[i+1][k]
            if pr[i][1]>1e-4:P.append([a,b,d] if 1 else 0);I.append(pr[i+1][2])
            if pr[i+1][1]>1e-4:P.append([a,d,c]);I.append(pr[i+1][2])
    return np.array(P),np.array(I)
def facen(T):n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);l=np.linalg.norm(n,axis=1);return n/np.maximum(l,1e-12)[:,None],l/2
def autonorm(T,deg):
    v,f=weld(T);n,a=facen(T);o=np.zeros((len(T),3,3));inc=collections.defaultdict(list)
    for i,q in enumerate(f):
        for j in q:inc[j].append(i)
    c=math.cos(math.radians(deg))
    for i,q in enumerate(f):
        for j in range(3):
            I=np.array(inc[q[j]]);s=(n[I]*a[I,None])[n[I]@n[i]>c].sum(0);o[i,j]=s/max(np.linalg.norm(s),1e-9)
    return o
def edg(T):return np.concatenate([T+(np.roll(T,-1,1)-T)*q for q in np.linspace(0,1,12,endpoint=False)]).reshape(-1,3)
# Zeichnung für Muster ohne neutrale Vorlage: Türen [Abstand Nase, Höhe Unterkante über Rumpfmitte/R, Breite, Höhe], Fensterreihen
DOOR={'b77w':[(6.9,-.16,1.07,1.9),(17.,-.16,1.07,1.9),(31.9,-.16,1.07,1.9),(46.6,-.16,1.07,1.9),(60.9,-.16,1.07,1.9)],'b752':[(5.35,-.1,.84,1.85),(14.2,-.1,.84,1.85),(37.7,-.1,.84,1.85)],'at72':[(4.1,-.72,1.3,1.55),(20.2,-.62,.78,1.75)],'a359':[(7.3,-.2,1.07,1.95),(19.6,-.2,1.07,1.95),(37.7,-.2,1.07,1.95),(53.2,-.2,1.07,1.95)]}
CARGO={'b77w':[(13.5,-.78,2.7,1.7),(51.5,-.78,1.8,1.7)],'b752':[(10.6,-.86,1.4,1.1),(31.5,-.86,1.4,1.1)],'a359':[(12.2,-.8,2.7,1.7),(47.3,-.8,2.7,1.7)]}
ROWS={'b77w':(.19,8.1,60.1,.533,.27,.38)}
def bake(k,T,UV,tid,val,reg,mt,L,z0,R,yc):
    SS=2;names=sorted({t for t in tid if t});id_=np.array([names.index(t) if t else -1 for t in tid]);off=[];o=0;wh=[]
    for n in names:a=TEX[n];off.append(o);o+=a.size;wh.append(a.shape[::-1])
    tex=np.concatenate([TEX[n].ravel() for n in names]) if names else np.zeros(1,np.float32);off=np.array(off or [0]);wh=np.array(wh or [[1,1]]);at=np.full((AH,AW),.9,np.float32)
    def r(key,sel,u,v,d):
        x,y,w,h=REG[key];P=np.stack([u*w*SS,v*h*SS,d],2)[sel];zb_=np.full((h*SS,w*SS),1e9);im=np.full((h*SS,w*SS),np.nan,np.float32);tx_(P,UV[sel],val[sel],id_[sel],tex,off,wh,zb_,im);return im
    def put(key,im):
        x,y,w,h=REG[key]
        if np.isnan(im).all():im[:]=.8
        i=ndi.distance_transform_edt(np.isnan(im),return_distances=False,return_indices=True);im=im[i[0],i[1]];at[y:y+h,x:x+w]=im.reshape(h,SS,w,SS).mean((1,3))
    x,y,z=T[...,0],T[...,1],T[...,2];cx=x.mean(1)
    f=mt['F'];q=r('F',(reg==F)&(cx<.02),(z-f[0])/(f[1]-f[0]),(f[3]-y)/(f[3]-f[2]),x)
    fl=k not in TEXOK and k not in OWN+['c172'] or k=='a359'
    nm=lambda im,t:np.clip(im*t/max(np.nanpercentile(im,70),.3),0,1)
    q=nm(q,.93)
    w_,h_=q.shape[1],q.shape[0];U=lambda a:(a+z0-f[0])/(f[1]-f[0])*w_;Vv=lambda a:(f[3]-a)/(f[3]-f[2])*h_;I=None
    if k in DOOR or k in ROWS:
        q0=np.nan_to_num(q,nan=.93);im=Image.fromarray((q0*255).astype(np.uint8));D=ImageDraw.Draw(im)
        if k in DOOR:
            for a in np.arange(z0+L*.06,z0+L*.93,2.7):D.line([(U(a-z0),0),(U(a-z0),h_)],fill=222,width=2)
            for a in(-.62,-.05,.62):D.line([(U(L*.07),Vv(yc+R*a)),(U(L*.9),Vv(yc+R*a))],fill=224,width=2)
        if k=='at72':q0=ndi.grey_opening(q0,size=(25,1))
        im=Image.fromarray(np.where(q0<.5,q0*255,np.asarray(im)).astype(np.uint8));D=ImageDraw.Draw(im)  # Fenster liegen über den Stößen
        if k in ROWS:
            ry,a,b,pt,ww,hh=ROWS[k]
            for c in np.arange(a,b,pt):
                if any(abs(c-d[0])<d[2]/2+.28 for d in DOOR[k]):continue
                s=3;D.rounded_rectangle([U(c-ww/2),Vv(yc+R*ry+hh/2),U(c+ww/2),Vv(yc+R*ry-hh/2)],radius=(U(ww)-U(0))*.42,fill=14)
        for c,b,ww,hh in DOOR.get(k,[])+CARGO.get(k,[]):
            bx=[U(c-ww/2),Vv(yc+R*b+hh),U(c+ww/2),Vv(yc+R*b)];D.rounded_rectangle(bx,radius=8,outline=120,width=3)
            if hh>1.72 or k=='at72':D.rounded_rectangle([U(c-.1),Vv(yc+R*b+hh*.74),U(c+.1),Vv(yc+R*b+hh*.56)],radius=4,fill=16)
        q=np.where(np.isnan(q),np.nan,np.asarray(im)/255.).astype(np.float32)
    if k in('b744','a332','b763'):  # blasse Kabinenfenster der Vorlage als Glas kennzeichnen
        u=np.nan_to_num(q,nan=.93);lb,n=ndi.label(u<(.74 if k=='b744' else .7));mx,my=w_/(f[1]-f[0]),h_/(f[3]-f[2]);c=0
        for i,sl in enumerate(ndi.find_objects(lb)):
            hh,ww=(sl[0].stop-sl[0].start)/my,(sl[1].stop-sl[1].start)/mx
            if .14<ww<.5 and .18<hh<.62 and sl[1].start/w_>.03 and sl[1].start/w_<.83:
                B=lb[sl]==i+1
                if B.mean()>.4:q[sl]=np.where(ndi.binary_fill_holes(B),.05,q[sl]);c+=1
        print('  Fenster',c)
    if k in('a320','a20n','a21n'):  # breite, weiche Grauschleier der Vorlage zurücknehmen, Türen dafür scharf nachziehen
        q=np.where(q>.66,.93-(.93-q)*.22,q);im=Image.fromarray((np.nan_to_num(q,nan=.93)*255).astype(np.uint8));D=ImageDraw.Draw(im)
        for a,c in((.1245,.1455),(.7765,.8035)) if k!='a21n' else((.1025,.1245),(.8095,.8335)):D.rounded_rectangle([a*w_,.152*h_,c*w_,.48*h_],radius=14,outline=112,width=3)
        q=np.where(np.isnan(q),np.nan,np.asarray(im)/255.).astype(np.float32)
    put('F',q)
    for key,rg,sg in(('Wt',W,1),('Wb',W,-1),('H',H,1)):
        m=mt['H' if key=='H' else 'W'];ny=facen(T)[0][:,1];s=(reg==rg)&(cx<0);im=r(key,s,-x/m[0],(z-m[1]*-x-m[2])/(m[3]-m[2]),-sg*y);g=np.nanpercentile(im,60) if s.any() else .7
        if fl and k!='a359':
            h2,w2=im.shape;im=np.where(np.isnan(im),im,.72*np.where(im<.3,im/.72,1));e=np.zeros_like(im);im[:,::w2//13]*=.9;im[(np.array([.16,.3,.52,.7])*h2).astype(int)]*=.9
        else:im=np.clip(im*.74/max(g,.25),0,1)
        put(key,im)
    m=mt['V'];im=r('V',(reg==V)&(cx<.03),(z-m[4]*(y-m[2])-m[0])/(m[1]-m[0]),(m[3]-y)/(m[3]-m[2]),x);put('V',nm(im,.93))
    m=mt['N']
    if m:im=r('N',(reg==N)&(x.max(1)<m[4]+m[5]*.2)&(cx>m[4]-m[5]*1.3),(z-m[0])/(m[1]-m[0]),(m[3]-y)/(m[3]-m[2]),x);put('N',nm(im,.9))
    return at
_L=ms.lib;_C=ctypes;_V=_C.c_void_p;_S=_C.c_size_t;_L.meshopt_simplifyWithAttributes.argtypes=[_V,_V,_S,_V,_S,_S,_V,_S,_V,_S,_V,_S,_C.c_float,_C.c_uint,_V];_L.meshopt_simplifyWithAttributes.restype=_S
def simp(v,f,e,nrm,w=.02,tgt=0):
    d=np.zeros(f.size,np.uint32);I=f.reshape(-1).astype(np.uint32);P=np.ascontiguousarray(v,np.float32);N_=np.ascontiguousarray(nrm,np.float32);W_=np.full(3,w,np.float32);r=_C.c_float()
    n=_L.meshopt_simplifyWithAttributes(d.ctypes.data,I.ctypes.data,I.size,P.ctypes.data,len(P),12,N_.ctypes.data,12,W_.ctypes.data,3,None,tgt,e,ms.SIMPLIFY_ERROR_ABSOLUTE|ms.SIMPLIFY_PRUNE,_C.byref(r));return d[:n].reshape(-1,3).astype(int)
def steil(P,b,win=6.5):
    """Sharklets: Mittellinie messen und oberhalb des Übergangsbogens auf 6,5° aus der Senkrechten stellen, Spitze und Spannweite bleiben (wirkt nicht, wenn die Quelle schon steil steht)"""
    q=np.concatenate([edg(p['v']) for p in P]);a=np.abs(q[:,0]);xt=a.max();q=q[a>xt-1.6];a=np.abs(q[:,0]);yb=np.percentile(q[a<xt-1.35][:,1],50);H_=q[:,1].max()-yb;h=np.linspace(.06,1,24)*H_;xc=[]
    for c in h:
        s=np.abs(q[:,1]-yb-c)<.07;xc.append(np.median(a[s]) if s.sum()>3 else np.nan)
    xc=np.array(xc);g=~np.isnan(xc);xc=np.interp(h,h[g],xc[g]);u=h>H_*.5;print('  Sharklet Höhe',round(H_,2),'Neigung vorher',round(math.degrees(math.atan(np.polyfit(h[u],xc[u],1)[0])),1),'°')
    tg=xc[-1]-(H_-h)*math.tan(math.radians(win));t=np.clip(h/(H_*.34),0,1);sf=np.maximum(0,tg-xc)*t*t*(3-2*t);sf[-1]=0
    for p in P:
        v=p['v'];ax=np.abs(v[...,0]);d=v[...,1]-yb;m=np.clip((ax-(xt-1.35))/.35,0,1)*(d>0);p['v']=v.copy();p['v'][...,0]+=np.sign(v[...,0])*m*np.interp(d,np.r_[0,h],np.r_[0,sf])
    q=np.concatenate([edg(p['v']) for p in P]);a=np.abs(q[:,0]);xc=[np.median(a[(np.abs(q[:,1]-yb-c)<.07)&(a>xt-1.6)]) for c in h[u]];print('  nachher',round(math.degrees(math.atan(np.polyfit(h[u],xc,1)[0])),1),'° Spannweite',round(2*a.max(),2))
def run(k,tg=(14500,3000,620)):
    P=parts(k);M=META[k];sh=-(M['z0']+M['L']*.455) if k in EXT else 0;L=M['L'];z0=M['z0']+sh;R=M['R'];yc=M['yc'];b=M['b'];E=M['E']
    A=[]
    for i,p in enumerate(P):
        M0=ev(p['an'],BASE);p['M0']=M0;p['v']=p['v']@M0[:3,:3].T+M0[:3,3];p['n']=p['n']@M0[:3,:3].T
    y0=min(p['v'][...,1].min() for p in P if p['m']!='x')
    for p in P:p['v']=p['v']+[0,-y0,sh]
    if k in('a320','a20n','a21n'):steil(P,b)
    SH=np.eye(4);SH[:3,3]=[0,-y0,sh];SI=np.linalg.inv(SH)
    rel=lambda p,S:SH@ev(p['an'],{**BASE,**S})@np.linalg.inv(p['M0'])@SI
    sig=lambda p:{a['s'] for a in p['an']}
    # Räder, Fans, Propeller herausziehen
    roll=[p for p in P if 'roll' in sig(p) and not re.search('(?i)brake|axle',p['name'])];fan=[p for p in P if 'fan' in sig(p)];x_={id(p) for p in roll+fan};P=[p for p in P if id(p) not in x_]
    legs=[];own_=[dict(s=0)];xT=[];xM=[];xO=[];xL=[]  # Zusatzkörper
    def leg(M_,c):
        if np.abs(M_-np.eye(4)).max()<1e-3:return 0
        for i,l in enumerate(legs):
            if np.linalg.norm((l['M']-M_)@np.r_[c,1])<.12 and np.abs(l['M'][:3,:3]-M_[:3,:3]).max()<.06:return i+1
        legs.append(dict(M=M_,c=c));return len(legs)
    wl=[]
    for p in roll:
        v,f=weld(p['v'],.004);cc=comps(f,len(v));Mg=rel(p,dict(gear=0))
        for c in np.unique(cc):
            q=v[np.unique(f[cc==c])];a,bb=q.min(0),q.max(0);r=max(bb[1]-a[1],bb[2]-a[2])/2
            if r<.12:continue
            wl.append([(a[0]+bb[0])/2,(a[1]+bb[1])/2,(a[2]+bb[2])/2,r,a[0],bb[0],Mg])
    wl.sort(key=lambda w:-w[3]);tyre=[]
    for w in wl:
        for t in tyre:
            if math.hypot(w[1]-t[1],w[2]-t[2])<.28 and w[4]<t[5]+.03 and w[5]>t[4]-.03:
                break
        else:
            if w[3]<(.17 if k in('c172','at72') else .3):continue
            # ein Körper über mehrere Reifen (beide Seiten) auftrennen
            if w[5]-w[4]>w[3]*1.25:
                q=np.concatenate([p['v'].reshape(-1,3) for p in roll]);s=q[(np.abs(np.hypot(q[:,1]-w[1],q[:,2]-w[2])-w[3])<w[3]*.12)&(q[:,0]>=w[4]-.01)&(q[:,0]<=w[5]+.01)][:,0];s=np.sort(s);g=np.where(np.diff(s)>.08)[0];e=np.r_[0,g+1,len(s)]
                for a,bb in zip(e[:-1],e[1:]):
                    if bb-a>6:tyre.append([0,w[1],w[2],w[3],s[a]-.02,s[bb-1]+.02,w[6]])
            else:tyre.append(w)
    for w in tyre:w[5]=max(w[5],w[4]+w[3]*.45)
    for w in sorted(tyre,key=lambda w:w[2]):
        o=next((i for i,q in enumerate(own_) if q['s']==11 and math.hypot(q['c'][1]-w[1],q['c'][2]-w[2])<.1),None)
        if o is None:own_.append(dict(s=11,x=[1,0,0],a=-1/w[3],c=[0,w[1],w[2]],t=[0,0,0]));o=len(own_)-1
        cx=(w[4]+w[5])/2;l=leg(w[6],np.array([cx,w[1],w[2]]));r=w[3];hw=(w[5]-w[4])/2
        if w[2]<z0+.36*L and l:legs[l-1]['n']=1
        pr=[(-hw*.45,0,HUB),(-hw*.5,r*.5,HUB),(-hw*.92,r*.6,TYRE),(-hw*.95,r*.82,TYRE),(-hw*.55,r,TYRE),(hw*.55,r,TYRE),(hw*.95,r*.82,TYRE),(hw*.92,r*.6,TYRE),(hw*.5,r*.5,HUB),(hw*.45,0,HUB)]
        for lv in range(3):
            q=pr if lv==0 else [pr[0],pr[2],pr[4],pr[5],pr[7],pr[9]] if lv==1 else [pr[2],pr[4],pr[5],pr[7]];T,I=lathe(cx,w[1],w[2],q,'x',18 if lv==0 else 9 if lv==1 else 5);xT.append((lv,T));xM.append(I);xO.append(o);xL.append(l)
    FD=[]
    if k in('at72','c172'):
        fx=[]
        for p in fan:
            cx=p['v'].reshape(-1,3);c=(cx.min(0)+cx.max(0))/2;o=next((i for i,q in enumerate(own_) if q['s']==10 and abs(q['c'][0]-c[0])<.5),None)
            if o is None:own_.append(dict(s=10,x=[0,0,1],a=1.,c=list(c),t=[0,0,0]));o=len(own_)-1
            own_[o]['r']=max(own_[o].get('r',0),np.hypot(cx[:,0]-c[0],cx[:,1]-c[1]).max());p['own']=o;p['mat']=PROP if 'lade' in p['name'] or k=='c172' else FLAT;P.append(p)
        FD=[[round(float(x),3) for x in(*o['c'],o['r'])] for o in own_ if o['s']==10]
    else:
        for x,y,r in E:
            for s in(1,-1):
                c=None
                for p in fan:
                    q=p['v'].reshape(-1,3);q=q[np.hypot(q[:,0]-x*s,q[:,1]-y)<r*1.25]
                    if len(q)<6:continue
                    a,bb=q.min(0),q.max(0);rr=max(bb[0]-a[0],bb[1]-a[1])/2
                    if c is None or rr>c[1]+.06 or abs(rr-c[1])<.06 and a[2]<c[0][2]:c=(np.array([(a[0]+bb[0])/2,(a[1]+bb[1])/2,a[2]]),rr)
                if c is None:print('  kein Fan',x*s);continue
                c,rr=c;own_.append(dict(s=10,x=[0,0,1],a=1.,c=list(c),t=[0,0,0],r=rr));o=len(own_)-1
                for lv in range(3):T,I=lathe(*c,[(-.36*rr,0,FAN),(-.18*rr,.14*rr,FAN),(0,.3*rr,FAN),(.03*rr,1.03*rr,FAN)][0 if lv<2 else 2:] if lv<2 else [(0,0,FAN),(0,1.03*rr,FAN)],'z',20 if lv==0 else 10 if lv==1 else 6);xT.append((lv,T));xM.append(I);xO.append(o);xL.append(0)
    # übrige Teile: Beinzuordnung und eigene Bewegung
    ow=[]
    for p in P:
        p.setdefault('own',0);p['leg']=0;q=p['v'].reshape(-1,3);c=(q.min(0)+q.max(0))/2;s=sig(p);p['gear']=False
        if p['own']:continue
        Mg=rel(p,dict(gear=0)) if 'gear' in s else np.eye(4);mv=np.abs((Mg-np.eye(4))@np.r_[c,1]).max()>.05 or np.abs(Mg[:3,:3]-np.eye(3)).max()>.1
        if 'gear' in s:
            p['gear']=mv
            if mv:
                ds=[np.linalg.norm((l['M']-Mg)@np.r_[c,1]) for l in legs]
                if ds:
                    i=int(np.argmin(ds))
                    if ds[i]<.35:p['leg']=i+1
                    else:
                        cz=[np.linalg.norm(l['c']-c) for l in legs];p['leg']=int(np.argmin(cz))+1  # Streben und Klappen laufen mit dem nächsten Bein
                continue
        for g in('flap','slat','spoil','elev','rud','ailL','ailR','rev'):
            if g not in s:continue
            Mo=rel(p,{g:1})
            if np.abs((Mo-np.eye(4))@np.r_[c,1]).max()<.01 and np.abs(Mo[:3,:3]-np.eye(3)).max()<.02:continue
            te=q[q[:,2]>np.percentile(q[:,2],85)];d=(te@Mo[:3,:3].T+Mo[:3,3]-te).mean(0);wt={'spoil':d[1],'elev':d[1],'rud':d[0],'ailL':-d[1],'ailR':d[1]}.get(g,1)
            if wt<0:Mo=rel(p,{g:-1})
            e=q[[0,len(q)//2,-1]];h=np.c_[e,np.ones(3)]
            for i,z in ow:
                if own_[i]['s']==SG.index(g) and np.abs(h@(z-Mo)[:3].T).max()<(.16 if g=='spoil' else .05):p['own']=i;break
            else:
                x,a,cc,t=screw(Mo);own_.append(dict(s=SG.index(g),x=x,a=a,c=cc,t=t));p['own']=len(own_)-1;ow.append((p['own'],Mo))
            break
    # Dreiecke sammeln
    T=np.concatenate([p['v'] for p in P]);NN=np.concatenate([p['n'] for p in P]);UV=np.concatenate([p['uv'] for p in P]);val=np.concatenate([np.full(len(p['v']),.05) if p['g'] else np.where(p['rgb']<.25,.1,.93) for p in P]).astype(np.float32);rgb=np.concatenate([p['rgb'] for p in P]);pid=np.repeat(np.arange(len(P)),[len(p['v']) for p in P]);tid=np.concatenate([np.array([None if p['g'] else p['tex']]*len(p['v']),object) for p in P])
    fn,ar=facen(T);ok=(ar>1e-7)&(np.abs(T).max((1,2))<60)&(T[...,2].max(1)>z0-1.5)&(T[...,2].min(1)<z0+L+1.5);T,NN,UV,val,rgb,pid,tid,fn,ar=[a[ok] for a in(T,NN,UV,val,rgb,pid,tid,fn,ar)]
    vis,bk=visAO(T,nd=96);ok=vis>0;q=comps(weld(T,.004)[1],len(weld(T,.004)[0]));q=q+pid*100000;_,q=np.unique(q,return_inverse=True);h=np.bincount(q,bk*ar)[q]/np.maximum(np.bincount(q,vis*ar)[q],1e-9);r_=bk/np.maximum(vis,1);fl=((h>.03)&(r_>-.35)|(r_>.4)) if k in EXT else np.zeros(len(T),bool)  # Umlaufsinn nach außen drehen
    T[fl]=T[fl][:,::-1];UV[fl]=UV[fl][:,::-1];NN[fl]=-NN[fl][:,::-1];fn[fl]*=-1;s=(fn[:,None]*NN).sum(2)<0;NN[s]*=-1
    c=T.mean(1);X=np.abs(c[:,0]);Y=c[:,1];Z=c[:,2];vv,ff=weld(T,.004);ff=ff+0;cp=comps(ff,len(vv))
    _,body=np.unique(np.stack([pid,cp],1),axis=0,return_inverse=True);body=body.reshape(-1);nb_=body.max()+1;lo=np.full((nb_,3),1e9);hi=-lo
    for i in range(3):np.minimum.at(lo,body,T[:,i]);np.maximum.at(hi,body,T[:,i])
    ba=np.bincount(body,ar);gear=np.array([p['gear'] for p in P])[pid];po=np.array([p['own'] for p in P])[pid];pl=np.array([p['leg'] for p in P])[pid];gl=np.array([p['g'] for p in P])[pid];pm=np.array([p.get('mat',-1) for p in P])[pid];mm=np.array([p['m'] for p in P])[pid]
    CO=np.zeros((nb_,3,3));np.add.at(CO,body,ar[:,None,None]*fn[:,:,None]*fn[:,None,:]);flatb=np.linalg.eigvalsh(CO)[:,2]/np.maximum(ba,1e-9)  # ebene Körper: Fahrwerksklappen
    m=np.full(len(T),FLAT);inF=(X<R*1.06)&(Y>yc-R*1.45)&((np.hypot(X,Y-yc)<R*1.34)|((k=='b744')&(Z<z0+L*.5)&(Y<yc+R*1.9)))
    yT=yc+R*1.02;fin=(X<max(.34,R*.22))&(Y>yT)&(Z>z0+L*.6);hs=(Z>z0+L*.74)&~fin&(~inF|(Y>yc+R*1.3))&(X>.3);wi=~inF&~fin&~hs
    m[wi]=W;m[hs]=H;m[inF]=F;m[fin]=V
    if k=='at72':m[(X<.5)&(Y>yc+R*.95)&(Z<z0+L*.6)&inF]=F
    nx,ny=np.abs(fn[:,0]),np.abs(fn[:,1]);m[(m==W)&(ny<.3)&(X>b*.455)]=FLAT;m[(m==W)&(ny<.25)&(Y<yc)&(X<b*.4)]=FLAT
    NM=None;eng=np.zeros(len(T),bool)
    for ei,(x,y,r) in enumerate(E if k!='at72' else []):
        d=np.hypot(T[...,0]-np.sign(c[:,:1])*x,T[...,1]-y);ins=(d<r*1.3)
        fr_=np.bincount(body,ins.mean(1)*ar)/np.maximum(ba,1e-9);e=(fr_[body]>.93)&(hi[body,2]-lo[body,2]<r*9)&(po==0)|(fr_[body]>.93)&np.array([own_[i]['s']==5 for i in po]);e&=~gear;eng|=e
        fz=[o['c'][2] for o in own_ if o['s']==10 and abs(abs(o['c'][0])-x)<1];fz=fz[0] if fz else z0+L*.3;fr0=[o.get('r',r) for o in own_ if o['s']==10 and abs(abs(o['c'][0])-x)<1];fr0=fr0[0] if fr0 else r
        rad=np.stack([c[:,0]-np.sign(c[:,0])*x,c[:,1]-y],1);rl=np.linalg.norm(rad,axis=1);out=(rad*fn[:,:2]).sum(1)/np.maximum(rl,1e-6);zf=T[e][:,:,2].min() if e.any() else 0;ze=T[e][:,:,2].max() if e.any() else 0
        m[e]=N;m[e&((rl<fr0*.93)&(Z>fz))]=HOT;m[e&(out<-.2)&(Z<fz+.1)]=LIP;m[e&(out<-.05)&(Z>fz)]=DARK;m[e&(Z<zf+r*.13)]=LIP;m[e&(mm=='m')&(rl<fr0)]=HOT
        if ei==0 and e.any():NM=[zf,zf+(ze-zf),y-r*1.22,y+r*1.22,-x,r]
    m[gear&~np.isin(m,(F,))]=GEAR;m[gear&(flatb[body]>.82)&(ba[body]>.5)]=FLAT
    m[gl&(m!=F)]=GLASS;m[pm>=0]=pm[pm>=0]
    und=(Y<yc-R*1.0)&(m==W)&(X<R*2.2)&~eng;m[und&(rgb<.3)]=DARK
    # Sichtbare Haut
    if k=='at72':ok|=pm>=0
    # Projektionen
    f=(z0-.05,z0+L+.05,min(T[ok&(m==F)][...,1].min(),yc-R)-.05,T[ok&(m==F)][...,1].max()+.05);mt=dict(F=f)
    for key,rg in(('W',W),('H',H)):
        t=edg(T[ok&(m==rg)]);ax=np.abs(t[:,0]);hb=ax.max()+.02;q=np.linspace(.45,.9,8)*hb;le=[t[np.abs(ax-a)<hb*.035][:,2].min() for a in q];s=np.polyfit(q,le,1)[0];zz=t[:,2]-s*ax;mt[key]=(hb,s,np.percentile(zz,.1)-.03,np.percentile(zz,99.9)+.03)
    t=edg(T[ok&(m==V)]);q=np.linspace(.35,.9,8)*(t[:,1].max()-yT)+yT;le=[t[np.abs(t[:,1]-a)<.3][:,2].min() for a in q];s=np.polyfit(q,le,1)[0];zz=t[:,2]-s*(t[:,1]-yT);mt['V']=(np.percentile(zz,1)-.05,zz.max()+.05,yT-.05,t[:,1].max()+.05,s);mt['N']=NM
    at=bake(k,T,UV,tid,val,m,mt,L,z0,R,yc);Image.fromarray((np.clip(at,0,1)*255).astype(np.uint8)).save(OUT+f'flx_{k}.png')
    T,NN,m,po,pl,fn,ar,pid=[a[ok] for a in(T,NN,m,po,pl,fn,ar,pid)]
    rng=np.random.default_rng(4);n=np.clip((ar*55).astype(int),1,900);ti=np.repeat(np.arange(len(T)),n);w=rng.dirichlet([1,1,1],len(ti));SP=np.r_[np.einsum('tc,tcx->tx',w,T[ti]),T.reshape(-1,3)];SN=np.r_[np.einsum('tc,tcx->tx',w,NN[ti]),NN.reshape(-1,3)];tree=cKDTree(SP)
    key=po*1000+pl*100+m;key=np.where(0,0,key);res=[]
    for lv,tt in enumerate(tg):
        er=(.0025,.014,.07)[lv]
        for it in range(16):
            o=[]
            for g in np.unique(key):
                s=key==g;v,f_=weld(T[s],(.0025,.02,.1)[lv]);nv=np.zeros_like(v);np.add.at(nv,f_.reshape(-1),NN[s].reshape(-1,3));nv/=np.linalg.norm(nv,axis=1)[:,None]+1e-9;mn=(.07,.5,1.5)[lv];mg=g%100
                f_=f_[(f_[:,0]!=f_[:,1])&(f_[:,1]!=f_[:,2])&(f_[:,0]!=f_[:,2])]
                if not len(f_):continue
                cc=comps(f_,len(v));nc=cc.max()+1;l2=np.full((nc,3),1e9);h2=-l2
                for i in range(3):np.minimum.at(l2,cc,v[f_[:,i]]);np.maximum.at(h2,cc,v[f_[:,i]])
                dg=np.linalg.norm(h2-l2,axis=1);f_=f_[dg[cc]>mn*(1.6 if mg in(GEAR,DARK,HOT) else 1)]
                if not len(f_):continue
                f_=simp(v,f_,er*(1.8 if mg in(GEAR,DARK,HOT,LIP) else 1),nv,(.02,.008,.004)[lv])
                if len(f_) and not(lv==2 and mg in(GEAR,DARK,HOT) and len(f_)<30):o.append((g,v[f_]))
            tot=sum(len(q[1]) for q in o)
            if tot<=tt:break
            if lv and er>(0,.05,.3)[lv]:  # nicht-mannigfaltige Reste mit Quadriken weiter kürzen
                import fast_simplification as fs
                for i,(g,t) in enumerate(o):
                    if len(t)<12:continue
                    v,f_=weld(t,1e-4);n=max(6,int(len(f_)*tt/tot))
                    try:a,b_=fs.simplify(v.astype('f4'),f_.astype('i4'),target_count=n,agg=5);o[i]=(g,np.clip(np.asarray(a,float),v.min(0)-.02,v.max(0)+.02)[np.asarray(b_)])
                    except Exception:pass
                tot=sum(len(q[1]) for q in o)
                if tot>tt*1.15:  # kleinste Körper weglassen
                    l=[]
                    for g,t in o:
                        v,f_=weld(t,1e-4);cc=comps(f_,len(v));a=facen(t)[1]
                        for c_ in np.unique(cc):l.append((a[cc==c_].sum()/max(1,(cc==c_).sum())**.6,g,t[cc==c_]))
                    l.sort(key=lambda q:-q[0]);o=[];n=0
                    for a,g,t in l:
                        if n+len(t)<=tt*1.15:o.append((g,t));n+=len(t)
                break
            er*=1.3
        To=np.concatenate([q[1] for q in o]);Ko=np.concatenate([np.full(len(q[1]),q[0]) for q in o]);fo,ao=facen(To);ok2=ao>1e-7;To,Ko,fo=To[ok2],Ko[ok2],fo[ok2]
        if lv==0:  # lange Hautdreiecke teilen, sonst zieht die Umgebungsschattierung Streifen
            for _ in range(4):
                e=np.linalg.norm(np.roll(To,-1,1)-To,axis=2)>2.3;e[~np.isin(Ko%100,(F,))]=False
                if not e.any():break
                T2=list(To[~e.any(1)]);K2=list(Ko[~e.any(1)])
                for t,k_,q in zip(To[e.any(1)],Ko[e.any(1)],e[e.any(1)]):
                    md=(t+np.roll(t,-1,0))/2;n=q.sum()
                    if n==3:l=[[t[0],md[0],md[2]],[md[0],t[1],md[1]],[md[2],md[1],t[2]],[md[0],md[1],md[2]]]
                    elif n==1:i=int(np.argmax(q));a,b_,c_=t[i],t[(i+1)%3],t[(i+2)%3];l=[[a,md[i],c_],[md[i],b_,c_]]
                    else:i=int(np.argmin(q));a,b_,c_=t[i],t[(i+1)%3],t[(i+2)%3];m1,m2=md[(i+1)%3],md[(i+2)%3];l=[[a,b_,m1],[a,m1,m2],[m2,m1,c_]]
                    T2+=[np.array(x) for x in l];K2+=[k_]*len(l)
                To=np.array(T2);Ko=np.array(K2)
            fo,ao=facen(To)
        d,i=tree.query(To.reshape(-1,3),k=14);fr2=np.repeat(fo,3,0)[:,None];dt=(SN[i]*fr2).sum(2);wt=np.where(dt>.45,1/(d+.004)**1.5,0);nn=(SN[i]*wt[...,None]).sum(1);l=np.linalg.norm(nn,axis=1);nn=np.where(l[:,None]>1e-6,nn/np.maximum(l,1e-9)[:,None],np.repeat(fo,3,0)).reshape(-1,3,3)
        O,Lg,Mt=Ko//1000,Ko//100%10,Ko%100
        for (lx,t),im,oo,ll in zip(xT,xM,xO,xL):
            if lx!=lv:continue
            To=np.r_[To,t];nn=np.r_[nn,autonorm(t,42)];O=np.r_[O,np.full(len(t),oo)];Lg=np.r_[Lg,np.full(len(t),ll)];Mt=np.r_[Mt,im]
        q=To.reshape(-1,3);ao=visAO(T,q,nn.reshape(-1,3),nd=64,g=.06);ao=np.where(np.repeat(np.isin(Mt,(FAN,)),3),.8,ao)
        res.append((To.astype(np.float32),nn.astype(np.float32),O.astype(np.uint8),Lg.astype(np.uint8),Mt.astype(np.uint8),ao.reshape(-1,3).astype(np.float32)));print(' ',k,'LOD',lv,len(To),'Dreiecke, Fehler',round(er,4),flush=True)
    rd=lambda a:[round(float(x),4) for x in a];J=dict(L=L,b=b,z0=round(z0,3),z1=round(z0+L,3),R=R,yc=yc,E=E,P=[[q['s'],rd(q['x']),round(q['a'],4),rd(q['c']),rd(q['t'])]+([round(float(q['r']),3)] if 'r' in q else []) if q['s'] else [0] for q in own_],G=[],pr=FD,reg={a:(rd(q) if q else None) for a,q in mt.items()},w=[[round(float((w[4]+w[5])/2),2),round(float(w[2]),2),round(float(w[3]),2)] for w in tyre])
    for l in legs:x,a,cc,t=screw(l['M']);J['G'].append([1 if l.get('n') else 0,rd(x),round(a,4),rd(cc),rd(t),round(float(l['c'][2]),3)])
    np.savez_compressed(OUT+f'flx_{k}.npz',**{f'{n}{i}':r[j] for i,r in enumerate(res) for j,n in enumerate('tnolma')});json.dump(J,open(OUT+f'flx_{k}.json','w'));print(k,'Teile',len(own_),'Beine',len(legs),'Reifen',len(tyre),'Fans',sum(o['s']==10 for o in own_),collections.Counter(SG[o['s']] for o in own_),flush=True)
if __name__=='__main__':
    for k in sys.argv[1:] or OWN+list(EXT)+['c172']:
        TEX.clear()
        try:run(k)
        except Exception:import traceback;traceback.print_exc();print(k,'FEHLER')
