# Kleinteile, die den Quellmodellen fehlen: UKW-/ATC-Antennen, Staurohre und Temperaturfühler (737, 747, 787, A380), Scheibenpfosten der 737-800. Nach win.py/nofan.py, vor pack.py
import sys;sys.path.insert(0,'/home/claude/conv')
from binio import *
from win import MT
# Antennen [Anteil der Rumpflänge, Winkel von oben in Grad, Höhe]; Sonden [Abstand von der Nase, Winkel]
AN={'b738':[(.24,0,.3),(.36,0,.12),(.30,180,.3),(.62,180,.28),(.2,180,.1)],'b744':[(.3,0,.36),(.44,0,.14),(.2,180,.34),(.66,180,.34)],'b789':[(.22,0,.32),(.36,0,.12),(.26,180,.32),(.64,180,.32)],'a388':[(.3,0,.36),(.42,0,.14),(.2,180,.34),(.62,180,.34)]};AN['b38m']=AN['b738']
PI={'b738':[(2.75,97),(2.75,109)],'b38m':[(2.75,97),(2.75,109)],'b744':[(3.6,112),(3.6,120)],'b789':[(2.9,112),(3.3,122)],'a388':[(3.4,118),(3.8,126)]}
for k in sys.argv[1:] or AN:
    h=load(k);s=h['s']
    if h.get('teile'):print(k,'schon erledigt');continue
    def tri(f):return np.concatenate([(m['V']['p'][:,:3]*s)[m['I']] for m in h['mesh'] if f(m) and not h['nodes'][m['n']]['a']])
    T=tri(lambda m:m['t']==MT[k]+'.webp');T=T[np.abs(T[:,:,0]).max(1)<4.5];z0=T[:,:,2].min();L=T[:,:,2].max()-z0;yc={'b744':.6,'a388':.2}.get(k,0);VV=[];II=[];nv=0
    def hit(z,a):
        """äußerster Treffer eines Strahls aus der Rumpfachse bei z unter dem Winkel a"""
        d=np.array([np.sin(a),np.cos(a),0.]);o=np.array([0,yc,z]);e1=T[:,1]-T[:,0];e2=T[:,2]-T[:,0];p=np.cross(d,e2);det=(e1*p).sum(1);ok=np.abs(det)>1e-9;det=np.where(ok,det,1);t=o-T[:,0];u=(t*p).sum(1)/det;q=np.cross(t,e1);v=(q@d)/det;w=(e2*q).sum(1)/det;g=ok&(u>=-.001)&(v>=-.001)&(u+v<=1.001)&(w>.3);return o+d*w[g].max() if g.any() else None
    def body(P,F,rgb):
        global nv
        P=np.array(P,float);c=P.mean(0);f=np.array(F);o=[];n=0;V=np.zeros(len(f)*3,D);q=P[f];N=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);x=((q.mean(1)-c)*N).sum(1)<0;q[x]=q[x][:,::-1];N[x]*=-1;N/=np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None]
        V['p'][:,:3]=np.round(q.reshape(-1,3)/s);V['n'][:,:3]=np.round(np.repeat(N,3,0)*127);V['c'][:,:3]=rgb;V['c'][:,3]=235;VV.append(V);II.append(np.arange(len(V)).reshape(-1,3)+nv);nv+=len(V)
    hexa=[(0,1,2),(1,3,2),(4,5,6),(5,7,6),(0,1,4),(1,5,4),(2,3,6),(3,7,6),(0,2,4),(2,6,4),(1,3,5),(3,7,5)]
    for f,a,H in AN[k]:
        a=np.radians(a);z=z0+L*f;c0,c1=H*1.15,H*.6;p=hit(z,a);p2=hit(z+c0,a)
        if p is None or p2 is None:print(k,'kein Treffer',f);continue
        u=np.array([np.sin(a),np.cos(a),0]);t=np.array([.022,0,0]);b=-u*.02;e=u*H;zz=np.array([0,0,1.])
        body([p+b-t,p+b+t,p2+b-t*.4,p2+b+t*.4,p+e+zz*H*.75-t*.35,p+e+zz*H*.75+t*.35,p+e+zz*(H*.75+c1)-t*.2,p+e+zz*(H*.75+c1)+t*.2],hexa,(232,234,236))
    for dz,a in PI[k]:
        for sd in(1,-1):
            a_=np.radians(a)*sd;p=hit(z0+dz,a_);u=np.array([np.sin(a_),np.cos(a_),0]);zz=np.array([0,0,1.]);w=np.cross(u,zz);e=p+u*.1
            body([p-u*.02-w*.012,p-u*.02+w*.012,p-u*.02-w*.008+zz*.12,p-u*.02+w*.008+zz*.12,e-w*.008-zz*.05,e+w*.008-zz*.05,e-w*.008+zz*.03,e+w*.008+zz*.03],hexa,(150,152,155))
            M=7;r=[e+(u*np.cos(q)+w*np.sin(q))*.0125 for q in np.linspace(0,2*np.pi,M,endpoint=False)];P=[x-zz*.2 for x in r]+[x+zz*.04 for x in r]+[e-zz*.2,e+zz*.07];F=[]
            for i in range(M):j=(i+1)%M;F+=[(i,j,i+M),(j,j+M,i+M),(i,j,2*M),(i+M,j+M,2*M+1)]
            body(P,F,(120,112,104))
    if k=='b738':# Pfosten zwischen den Cockpitscheiben, Lage wie bei der MAX, auf die Scheibenfläche gelegt
        G=tri(lambda m:m['g']);G=G[G[:,:,2].max(1)<-15];T=G;C=np.array([0,-15.2]);yc=.5
        for A,B in(((.0,.44,-17.25),(.0,.8,-16.92)),((.84,.44,-16.8),(.76,.79,-16.5)),((1.1,.31,-16.26),(.93,.79,-16.07))):
            for sd in((1,) if A[0]==0 else (1,-1)):
                R_=[]
                for t in np.linspace(0,1,6):
                    q=np.array(A)*(1-t)+np.array(B)*t;q[0]=q[0]*sd-.02;th=np.arctan2(q[0],-(q[2]-C[1]));row=[]
                    for d_ in(-.034,.034):# waagrechter Strahl von innen
                        a=th+d_;d=np.array([np.sin(a),0,-np.cos(a)]);o=np.array([0,q[1],C[1]]);e1=G[:,1]-G[:,0];e2=G[:,2]-G[:,0];p=np.cross(d,e2);det=(e1*p).sum(1);ok=np.abs(det)>1e-9;det=np.where(ok,det,1);tt=o-G[:,0];u=(tt*p).sum(1)/det;qq=np.cross(tt,e1);v=(qq@d)/det;w=(e2*qq).sum(1)/det;g=ok&(u>=-.02)&(v>=-.02)&(u+v<=1.02)&(w>.2)
                        if g.any():row.append(o+d*(w[g].max()+.012))
                    if len(row)==2:R_.append(row)
                print('Pfosten',A[0]*sd,len(R_))
                for a,b in zip(R_,R_[1:]):
                    P=np.array([a[0],a[1],b[0],b[1]]);N=np.cross(P[1]-P[0],P[2]-P[0]);N/=np.linalg.norm(N);N=N if N[2]<0 else -N;V=np.zeros(4,D);V['p'][:,:3]=np.round(P/s);V['n'][:,:3]=np.round(N*127);V['c']=[225,228,230,240];F=np.array([(0,1,2),(1,3,2)]);F=F if np.cross(P[1]-P[0],P[2]-P[0])@N>0 else F[:,::-1];VV.append(V);II.append(F+nv);nv+=4
    n=next(m['n'] for m in h['mesh'] if m['t']==MT[k]+'.webp' and not h['nodes'][m['n']]['a']);h['mesh'].append(dict(t=None,m='p',d=0,g=0,e=0,w=0,n=n,u=[0,0,1,1],V=np.concatenate(VV),I=np.concatenate(II)));h['teile']=1;save(k,h);print(k,'Dreiecke',nv)
