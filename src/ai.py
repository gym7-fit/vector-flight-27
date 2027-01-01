# Vereinfachte Verkehrsflugzeuge in zwei Detailstufen: eigene Muster und weitere freie FlightGear-Modelle (GPL), ohne Airline-Bemalung
import sys,re,glob,json,struct,os;sys.path.insert(0,'/home/claude/conv')
import numpy as np,fast_simplification as fs
from scipy.spatial import cKDTree
from fgx import model,ac2fg;from ac import load
A='/home/claude/ai/';R_='/home/claude/raw/ai/'
OWN=['a320','a20n','a21n','b738','b38m','b744','b789','a388','c172']
# Name, Triebwerke [x,y,Radius,z hinten], Quelle
EN={'a320':[[5.75,-1.75,1.2]],'a20n':[[5.63,-1.95,1.35]],'a21n':[[5.63,-1.95,1.35]],'b738':[[4.9,-1.75,1.1]],'b38m':[[5.14,-1.8,1.25]],'b744':[[13.46,-3.03,1.4],[21.23,-2.4,1.4]],'b789':[[9.42,-2.5,1.9]],'a388':[[14.9,-2.7,1.9],[25.7,-1.7,1.9]],'c172':[]}
EX={'e190':('E-jet-family','Models/erj190.ac'),'a332':('A330-200','Models/A330-243.xml'),'a359':('A350XWB','Models/A350XWB-900.xml'),'b77w':('777','Models/777-300ER.xml'),'b752':('757-200','Models/757-200.xml'),'b763':('767-300','Models/767-300.xml'),'at72':('ATR-72-500','Models/ATR-72-500.xml')}
SK='nterior|light|Light|Flightdeck|flightdeck|abin|ockpit|Service|Pushback|Stair|Followme|Catering|Baggage|OHpanel|pedestal|panel|Panel|Instrument|Effect|Human|Immat|Operation|Ground|shadow'
XN=r'(?i)spot$|cabin|light|shadow|antenn|orelinh|jour|cargodoor|interior|seat|glass_in|floor|PropBlur|blur|hotspot|cockpit|Fuselage\.002|inside|tunnel|pilot|static|vgen|strobe|PropBlades4|reverse_open|open[01]$'
def ex(k):
    r,g=EX[k]
    if g.endswith('.ac'):
        m,obs=load(A+r+'/'+g);ps=[dict(name=o['name'],v=ac2fg(o['v']),s=o['s'],an=[],file=g) for o in obs]
    else:ps=model(A+r+'/'+g,A+r,[lambda q:bool(re.search(SK,q[len(A):].split('/',1)[1]))])
    T=[];NM=[]
    for p in ps:
        if not p['s'] or re.search(XN,p['name']) or re.search('PWeng',p['file']):continue
        if k=='b763' and re.search('-ba.ac',p['file']):continue
        for f,m,q in p['s']:
            for i in range(1,len(q)-1):T.append([p['v'][q[0][0]],p['v'][q[i][0]],p['v'][q[i+1][0]]]);NM.append(p['name'])
    v=np.array(T)[:,:,[1,2,0]];return v,NM
def own(k):
    v=np.fromfile(R_+k+'.f32','f4').reshape(-1,3,3).astype(float);n=json.load(open(R_+k+'.json'))['n'];return v,None
def crease(V,F,deg=38):
    a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]];n=np.cross(b-a,c-a);l=np.linalg.norm(n,axis=1);u=n/np.maximum(l,1e-9)[:,None];inc=[[] for _ in range(len(V))]
    for i,f in enumerate(F):
        for q in f:inc[q].append(i)
    cs=np.cos(np.radians(deg));N=np.zeros((len(F),3,3))
    for i,f in enumerate(F):
        for j,q in enumerate(f):
            I=np.array(inc[q]);ok=u[I]@u[i]>cs;s=n[I[ok]].sum(0);N[i,j]=s/max(np.linalg.norm(s),1e-9)
    return N
def outer(v,seed=1):
    # nur behalten, was man von außen sieht
    rng=np.random.default_rng(seed);a=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)/2;n=np.clip((a*260).astype(int),1,4000);ti=np.repeat(np.arange(len(v)),n);r=rng.random((len(ti),2));m=r.sum(1)>1;r[m]=1-r[m];p=v[ti,0]+r[:,:1]*(v[ti,1]-v[ti,0])+r[:,1:]*(v[ti,2]-v[ti,0]);vis=np.zeros(len(v));D=[]
    for i in range(34):
        y=1-2*(i+.5)/34;q=np.sqrt(1-y*y);t=i*2.39996;D.append([np.cos(t)*q,y,np.sin(t)*q])
    for d in np.array(D):
        u=np.cross(d,[0,1,.01]);u/=np.linalg.norm(u);w=np.cross(d,u);g=.07;X=((p@u)/g).astype(int);Y=((p@w)/g).astype(int);X-=X.min();Y-=Y.min();W=X.max()+1;c=Y*W+X;z=p@d;zb=np.full(W*(Y.max()+1),1e9);np.minimum.at(zb,c,z);ok=z<zb[c]+.05;np.add.at(vis,ti[ok],1)
    return vis/np.maximum(n,1)*a,vis>0
def comps(F,nv):
    from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
    return connected_components(coo_matrix((np.ones(len(F)*2),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),shape=(nv,nv)),directed=False)[1]
def weld(v,g):
    V,inv=np.unique(np.round(v.reshape(-1,3)/g).astype(int),axis=0,return_inverse=True);F=inv.reshape(-1,3);ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]);M=np.zeros((len(V),3));n=np.bincount(inv.reshape(-1),minlength=len(V));P=v.reshape(-1,3)
    for i in range(3):M[:,i]=np.bincount(inv.reshape(-1),weights=P[:,i],minlength=len(V))/n
    F=F[ok];_,iu=np.unique(np.sort(F,1),axis=0,return_index=True);return M,F[np.sort(iu)],ok
def loft(v,zmin,zmax,nz,na):
    # glatter Rumpf: Querschnitte aus den sichtbaren Hautpunkten, links und rechts gleich
    a=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)/2;rng=np.random.default_rng(5);n=np.clip((a*220).astype(int),2,6000);ti=np.repeat(np.arange(len(v)),n);w=rng.dirichlet([1,1,1],len(ti));p=np.einsum('tc,tcx->tx',w,v[ti]);p=np.concatenate([p,v.reshape(-1,3)]);p=np.concatenate([p,p*[-1,1,1]])
    z0,z1=p[:,2].min(),p[:,2].max();L=z1-z0;t=np.linspace(0,1,nz);u=np.where(t<.3,(t/.3)**1.9*.13,np.where(t>.62,1-((1-t)/.38)**1.25*.34,.13+(t-.3)/.32*.53));st=z0+L*np.clip(u,.0015,.9985);th=np.linspace(0,2*np.pi,na,endpoint=False);C=[];R=[]
    for i,z in enumerate(st):
        d=max(.05,min(.5,.45*min(abs(st[min(i+1,nz-1)]-z) or 9,abs(z-st[max(i-1,0)]) or 9)));q=p[np.abs(p[:,2]-z)<d]
        while len(q)<60:d*=1.6;q=p[np.abs(p[:,2]-z)<d]
        y=q[:,1];cy=(np.percentile(y,1)+np.percentile(y,99))/2;an=np.arctan2(q[:,0],q[:,1]-cy)%(2*np.pi);rr=np.hypot(q[:,0],q[:,1]-cy);o=np.full(na,np.nan)
        for j,h in enumerate(th):
            e=np.abs((an-h+np.pi)%(2*np.pi)-np.pi)<np.pi/na*1.15
            if e.sum()>2:o[j]=np.percentile(rr[e],72 if R and abs(h-np.pi)>2.2 else 88)
        g=~np.isnan(o)
        if g.sum()<3:o[:]=np.nanmean(o) if g.any() else .05
        else:o=np.interp(np.arange(na),np.r_[np.where(g)[0]-na,np.where(g)[0],np.where(g)[0]+na],np.r_[o[g],o[g],o[g]])
        C.append(cy);R.append((o+np.roll(o[::-1],1))/2)
    R=np.array(R);C=np.array(C)
    for i in range(int(nz*.6),nz):
        if R[i].max()>R[i-1].max()*1.03:R[i]=R[i-1]*.9;C[i]=C[i-1]+(C[i-1]-C[i-2])*.5
    R=np.array([np.median(R[max(i-3,0):i+4],axis=0) if 4<i<nz-5 and nz>20 else np.median([R[max(i-1,0)],R[i],R[min(i+1,nz-1)]],axis=0) if 2<i<nz-3 else R[i] for i in range(nz)]);R=(np.roll(R,1,1)+2*R+np.roll(R,-1,1))/4
    V=np.stack([R*np.sin(th),C[:,None]+R*np.cos(th),np.repeat(st[:,None],na,1)],2);F=[]
    for i in range(nz-1):
        for j in range(na):a,b=i*na+j,i*na+(j+1)%na;F+=[[a,b,a+na],[b,b+na,a+na]]
    V=V.reshape(-1,3);V=np.r_[V,[[0,C[0],z0]],[[0,C[-1],z1]]];m=len(V)
    for j in range(na):F.append([m-2,(j+1)%na,j]);F.append([m-1,(nz-1)*na+j,(nz-1)*na+(j+1)%na])
    return V,np.array(F)
def nac(x,y,r,zf,ze,pr,na,lo):
    # Triebwerksgondel als Drehkörper: Lippe, Haube, dunkler Einlauf, Düse
    P=[(zf+.55*r,0,5),(zf+.5*r,.8*r,5),(zf+.1*r,.84*r,4),(zf,.91*r,4),(zf+.1*r,.99*r,4),(zf+.32*r,1.03*r*pr[0],3)]
    L=ze-zf
    if not lo:P+=[(zf+.3*L,r*pr[1],3),(zf+.5*L,r*pr[2],3)]
    P+=[(zf+.72*L,r*pr[3],3),(zf+.9*L,r*.68,3),(zf+.9*L,r*.55,6),(ze+.06*L,r*.36,6),(ze+.16*L,.05*r,6)]
    V=[];F=[];I=[]
    for q,(z,ra,i) in enumerate(P):
        for j in range(na):t=2*np.pi*j/na;V.append([x+ra*np.sin(t),y+ra*np.cos(t),z])
    for q in range(len(P)-1):
        for j in range(na):a,b=q*na+j,q*na+(j+1)%na;F+=[[a,b,a+na],[b,b+na,a+na]];I+=[P[q+1][2]]*2
    return np.array(V),np.array(F),np.array(I)
def run(k):
    v,nm=own(k) if k in OWN else ex(k)
    w=np.ptp(v,axis=1).max(1);v=v[w>.02]; nm=[a for a,b in zip(nm,w>.02) if b] if nm else None
    # Bodenhöhe: tiefster Punkt der Räder
    zmin,zmax=v[...,2].min(),v[...,2].max();L=zmax-zmin;y0=np.percentile(v[...,1],0) if k!='c172' else v[...,1].min();v[...,1]-=y0
    b=np.abs(v[...,0]).max()*2;rs=np.random.default_rng(2);rr=rs.dirichlet([1,1,1],(len(v),12));P=np.concatenate([v.reshape(-1,3),np.einsum('tkc,tcx->tkx',rr,v).reshape(-1,3)]);zz=(P[:,2]-zmin)/L
    s=P[(zz>.17)&(zz<.25)&(np.abs(P[:,0])<b*.12)];s=s[s[:,1]>s[:,1].max()*.25];R=np.abs(s[:,0]).max();top=np.percentile(s[:,1],99.5);yc=top-R*1.03
    if k=='c172':R=.577;yc=1.224
    if k=='b744':R=3.25;yc=5.6+.4+.0
    if k=='a388':R=3.57;yc=6.1+.2
    E=[]
    if k in EN:E=[[x,y-y0 if 0 else y+{'a320':3.75,'a20n':3.75,'a21n':3.75,'b738':3.35,'b38m':3.5,'b744':5.6,'b789':5,'a388':6.1}.get(k,0),r] for x,y,r in EN[k]]
    else:
        q=np.array([bool(re.search(r'(?i)nacelle|engine|turbofan|reverser',a)) for a in nm])
        if q.any():
            e=v[q].reshape(-1,3);e=e[e[:,0]>0]
            if len(e):x0,x1=np.percentile(e[:,0],[1,99]);ya,yb=np.percentile(e[:,1],[1,99]);r=(x1-x0)/2;E=[[(x0+x1)/2,ya+r,r]]
    c=v.mean(1);X=np.abs(c[:,0]);Y=c[:,1];Z=c[:,2];id_=np.full(len(v),2)
    inF=(X<R*1.06)&(Y>yc-R*1.25)&((np.hypot(X,Y-yc)<R*1.32)|((k=='b744')&(Z<zmin+L*.5)&(Y<yc+R*1.9)));id_[inF]=0
    id_[(X<R*.5)&(Y>yc+R*1.04)&(Z>zmin+L*.66)]=1
    if k=='at72':id_[(X<.45)&(Y>yc+R*1.04)&(Z>zmin+L*.66)]=1
    und=(Y<yc-R*1.02)&~inF;id_[und&(X<R*3.2)]=8
    for x,y,r in E:
        d=np.hypot(X-x,Y-y);n=d<r*1.16;zs=Z[n];
        if not len(zs):continue
        zf=np.percentile(zs,.5);id_[n]=3;id_[n&(Z<zf+r*.28)&(d>r*.72)]=4;id_[n&(d<r*.7)&(Z<zf+r*1.5)]=5;id_[n&(d<r*.8)&(Z>zf+r*3)]=6
    # Räder: dunkel, nah am Boden
    wr={'c172':.25,'at72':.45,'e190':.5}.get(k,.62 if L<50 else .72);hw=Y<wr*2;id_[hw&(id_!=3)&(id_!=5)&(id_!=4)]=7
    # flache Leuchtscheiben weg
    nv=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);nv/=np.linalg.norm(nv,axis=1)[:,None]+1e-12;ok=~((np.abs(nv[:,2])>.995)&(Z>zmax-5)&(X<3.5)&(id_!=0));v=v[ok];id_=id_[ok]
    va,vs=outer(v);v=v[vs];id_=id_[vs];va=va[vs];kt=None;out=[]
    NC=[]
    if k not in('c172','at72'):
        c=v.mean(1);X=np.abs(c[:,0]);Y=c[:,1];Z=c[:,2];dl=np.zeros(len(v),bool)
        for x,y,r in E:
            d=np.hypot(X-x,Y-y);n=(d<r*1.2)&np.isin(id_,(3,4,5,6,7,8));zs=Z[n&(id_==3)]
            if len(zs)<20:continue
            zf,ze=np.percentile(Z[n],.3)-.05,np.percentile(zs,97);pr=[]
            for q in(.1,.3,.5,.72):
                m=n&(np.abs(Z-(zf+q*(ze-zf)))<.09*(ze-zf));pr.append(float(np.clip(np.percentile(d[m],85)/r,.75,1.12)) if m.sum()>5 else 1.)
            dl|=n|((d<r*.98)&(Z>zf-.3)&(Z<ze+r));NC.append((x,y,r,zf,ze,pr))
        v=v[~dl];id_=id_[~dl]
    LF=k!='c172';v0=v[id_==0];vr=v[id_!=0] if LF else v;ir=id_[id_!=0] if LF else id_
    for lv,(tg,mx,gs,mn) in enumerate(((3000 if LF else 3000,5200,(.012,.03,.05,.075,.1,.13,.17),.35),(620,900,(.08,.14,.2,.28,.38,.5,.65),1.6))):
      for g in gs:
        g=g*(.35 if k=='c172' else 1);V,F,ok=weld(vr,g);cl=comps(F,len(V));fc=cl[F[:,0]];ng=cl.max()+1;lo=np.full((ng,3),1e9);hi=-lo
        np.minimum.at(lo,cl,V);np.maximum.at(hi,cl,V);dg=np.linalg.norm(np.maximum(hi-lo,0),axis=1);F=F[dg[fc]>mn]
        fc=cl[F[:,0]];cnt=np.bincount(fc,minlength=ng);ar_=np.bincount(fc,weights=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1),minlength=ng)
        # Dreiecke nach Fläche und Größe auf die Teile verteilen, jedes Teil einzeln vereinfachen
        wt=np.where(cnt>0,ar_**.55,0);wt/=wt.sum();Vs=[];Fs=[];o=0
        for c in np.argsort(-wt):
            if not cnt[c]:continue
            f=F[fc==c];u,iv=np.unique(f,return_inverse=True);vv=V[u];ff=iv.reshape(-1,3);t=max(8 if tg>2000 else 6,int(tg*wt[c]*1.05))
            if len(ff)>t*1.1 and len(ff)>60:
                # sehr dichte Teile erst weiter verschweißen
                e=np.linalg.norm(np.ptp(vv,axis=0))/90
                for _ in range(5):
                    if len(ff)<t*4:break
                    vv,ff,_o=weld(vv[ff],max(g,e));e*=1.5
            if len(ff)>t*1.1:
                try:vv,ff=fs.simplify(vv.astype('f4'),ff.astype('i4'),target_reduction=min(.995,1-t/len(ff)),agg=7)
                except Exception:pass
            vv=np.clip(np.asarray(vv,float),lo[c]-.02,hi[c]+.02)
            if len(ff):Vs.append(np.asarray(vv,float));Fs.append(np.asarray(ff)+o);o+=len(vv)
        V=np.concatenate(Vs);F=np.concatenate(Fs)
        if len(F)<=mx:break
      if 1:
        v2,f2=V,F
        v2=np.asarray(v2,float);f2=np.asarray(f2);ar=np.linalg.norm(np.cross(v2[f2[:,1]]-v2[f2[:,0]],v2[f2[:,2]]-v2[f2[:,0]]),axis=1);f2=f2[ar>1e-5]
        pid=ir[cKDTree(vr.mean(1)).query(v2[f2].mean(1))[1]];N=crease(v2,f2)
        if LF:
            a,bb=loft(v0,zmin,zmax,*((46,28) if lv==0 else (17,12)));pid=np.r_[pid,np.zeros(len(bb),int)];N=np.concatenate([N,crease(a,bb,75)]);f2=np.r_[f2,bb+len(v2)];v2=np.r_[v2,a]
        for x,y,r,zf,ze,pr in NC:
            for s in(1,-1):a,bb,ii=nac(x*s,y,r,zf,ze,pr,22 if lv==0 else 9,lv);pid=np.r_[pid,ii];N=np.concatenate([N,crease(a,bb,50)]);f2=np.r_[f2,bb+len(v2)];v2=np.r_[v2,a]
        C=np.concatenate([np.round(v2[f2].reshape(-1,3)*400),np.round(N.reshape(-1,3)*127),np.repeat(pid,3)[:,None]],1).astype(int);U,ix=np.unique(C,axis=0,return_inverse=True);ix=ix.reshape(-1)
        q=np.zeros(len(U),dtype=[('p','<i2',3),('a','<i2'),('n','i1',3),('b','i1')]);q['p']=U[:,:3];q['a']=U[:,6];q['n']=U[:,3:6];out.append((q.tobytes(),len(U),ix.astype('<u2').tobytes(),len(ix)))
    meta=dict(L=round(L,2),b=round(b,2),z0=round(zmin,2),z1=round(zmax,2),R=round(float(R),3),yc=round(float(yc),3),E=[[round(float(t),2) for t in e] for e in E]);print(k,meta,[o[3]//3 for o in out],len(v),{int(i):int((id_==i).sum()) for i in np.unique(id_)},flush=True);return meta,out
if __name__=='__main__':
    K=sys.argv[1:] or OWN+list(EX);H={};blob=b''
    for k in K:
        try:m,o=run(k)
        except Exception as e:import traceback;traceback.print_exc();print(k,'FEHLER',repr(e)[:200]);continue
        m['lod']=[]
        for p,nv,i,ni in o:
            blob+=b'\0'*(-len(blob)%4);a=len(blob);blob+=p;blob+=b'\0'*(-len(blob)%4);b=len(blob);blob+=i;m['lod'].append([a,nv,b,ni])
        H[k]=m
    json.dump(H,open(R_+'fleet.json','w'));open(R_+'fleet.bin','wb').write(blob);import zlib;print(len(blob),len(zlib.compress(blob,9)))
