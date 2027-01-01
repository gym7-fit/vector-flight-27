# 737-800 (CFM56-7B): Einlauflippe abrunden. Das FlightGear-Original hat eine spitzbogige Lippe mit geraden Flanken und einem Knick
# zur Verkleidung; hier wird jeder Längsschnitt durch zwei Viertel-Superellipsen ersetzt, die tangential in Verkleidung und Einlaufkanal
# übergehen. Lage der Vorderkante, Eckpunktzahl und Dreiecke bleiben gleich. Nach export.py einmal auf raw/air/b738.bin anwenden, dann pack.py.
import json,struct,sys,numpy as np
F=sys.argv[1] if len(sys.argv)>1 else '/home/claude/raw/air/b738.bin'
b=bytearray(open(F,'rb').read());h=struct.unpack('<I',b[:4])[0];j=json.loads(b[4:4+h]);base=4+h;s=j['s']
if j.get('cowl'):sys.exit('schon angewendet')
def get(m):
    o=base+m['o'];R=np.frombuffer(bytes(b[o:o+m['v']*20]),np.uint8).reshape(-1,20).copy();P=R[:,:6].copy().view('<i2').astype(float)*s
    I=np.frombuffer(bytes(b[base+m['io']:base+m['io']+m['i']*(4 if m['v']>65535 else 2)]),'<u4' if m['v']>65535 else '<u2').reshape(-1,3);return o,R,P,I
def slope(ms,c,th,z0,z1):
    """Steigung dr/dz der anschließenden Fläche im Schnitt mit Winkel th"""
    d=np.array([np.cos(th),np.sin(th)]);e=np.array([-d[1],d[0]]);Q=[]
    for _,_,P,I in ms:
        q=P[:,:2]-c;S=q@e;r=q@d;T=I[(P[I][:,:,2].min(1)<z1)]
        for a,k in((0,1),(1,2),(2,0)):
            u,v=T[:,a],T[:,k];g=(S[u]*S[v]<0);u,v=u[g],v[g];t=S[u]/(S[u]-S[v]);z=P[u,2]+(P[v,2]-P[u,2])*t;R=r[u]+(r[v]-r[u])*t;g=(R>.5)&(z<z1)&(z>z0);Q+=list(zip(z[g],R[g]))
    Q=np.array(Q);return np.polyfit(Q[:,0],Q[:,1],1)[0] if len(Q)>3 else None
for e in(-4.9,4.9):
    M=[m for m in j['mesh'] if m['e']==e and m['n']==0];lip=next(m for m in M if m['m']=='m');cow=[get(m) for m in M if m['t']=='b738_737800.webp'];duc=[get(m) for m in M if m['m']=='p' and not m['t']]
    o,R,P,I=get(lip);zt=P[:,2].min();c0=np.array([np.sign(e)*(5.16 if e<0 else 4.86),-1.82]);r=np.hypot(*(P[:,:2]-c0).T);L=(P[:,2]<zt+.34)&(r>.58)
    K,inv=np.unique(np.round(P[L]/s).astype(int),axis=0,return_inverse=True);inv=inv.reshape(-1);U=K*s;c=(U[:,:2].max(0)+U[:,:2].min(0))/2
    th=np.arctan2(U[:,1]-c[1],U[:,0]-c[0]);q=np.argsort(th);gap=np.diff(np.r_[th[q],th[q[0]]+2*np.pi]);cut=np.where(gap>.02)[0];cols=[];st=(cut[0]+1)
    q=np.roll(q,-st);cut=cut-st;cut=cut[cut>=0].tolist()+[len(q)-1];a=0
    for k in sorted(set(cut)):cols.append(q[a:k+1]);a=k+1
    n={len(x) for x in cols};print('Spalten',len(cols),'Ringe',n);assert len(n)==1
    G=[]
    for x in cols:# von außen hinten über die Spitze nach innen hinten ordnen
        p=U[x];rr=np.hypot(*(p[:,:2]-c).T);left=list(range(len(x)));i=int(np.argmax(rr+p[:,2]*.5));O=[i];left.remove(i)
        while left:i=min(left,key=lambda w:np.linalg.norm(p[w]-p[O[-1]]));O.append(i);left.remove(i)
        G.append([x[i] for i in O])
    G=np.array(G);X=U[G];N_=X.shape[1];sl=[]
    for p in X:
        t=np.arctan2(*(p.mean(0)[:2]-c)[::-1]);sl.append((slope(cow,c,t,p[0,2]-.01,p[0,2]+.45),slope(duc,c,t,p[-1,2]-.02,p[-1,2]+.45)))
    so,si=[np.array([np.nan if v is None else v for v in k],float) for k in zip(*sl)];print('Steigung außen',np.nanmin(so),np.nanmax(so),'innen',np.nanmin(si),np.nanmax(si))
    sm=lambda v:np.convolve(np.r_[(w:=np.where(np.isnan(v),np.nanmedian(v),v))[-3:],w,w[:3]],np.ones(7)/7,'valid')
    so,si=np.clip(sm(so),0,.3),np.clip(sm(si),-.05,.2);Y=X.copy()
    for k,p in enumerate(X):
        rr=np.hypot(*(p[:,:2]-c).T);d=(p[:,:2]-c)/rr[:,None];i=int(np.argmin(p[:,2]));z_t,r_t=p[i,2],rr[i]
        for A,sg,m,nn,ex in((range(0,i+1),1,so[k],i,2.35),(range(N_-1,i-1,-1),-1,si[k],N_-1-i,2.1)):
            ze,re=p[A[0],2],rr[A[0]];H=(re+m*(z_t-ze))-r_t
            for a,w in enumerate(A):
                f=np.pi/2*(a/nn)**.85;S=np.sin(f)**(2/ex);C=np.cos(f)**(2/ex) if a<nn else 0.;z=ze-(ze-z_t)*S;Y[k,w,2]=z;Y[k,w,:2]=c+d[w]*(re+m*(z-ze)-H*(1-C))
    print('Verschiebung max',np.abs(Y-X).max())
    du=np.roll(Y,-1,0)-np.roll(Y,1,0);dv=np.gradient(Y,axis=1);# Enden tangential zur Nachbarfläche
    for k in range(len(Y)):
        for w,m in((0,so[k]),(N_-1,si[k])):
            d=Y[k,w,:2]-c;d/=np.linalg.norm(d);v=np.r_[d*m,1.]*(-1 if w==0 else 1);dv[k,w]=v
    Nn=np.cross(du,dv);Nn/=np.linalg.norm(Nn,axis=2)[:,:,None]
    d=Y[:,0,:2]-c
    if (Nn[:,0,:2]*d).sum()<0:Nn=-Nn
    V=np.zeros_like(U);W=np.zeros_like(U);V[G]=Y;W[G]=Nn
    R[L,:6]=np.round(V[inv]/s).astype('<i2').view(np.uint8).reshape(-1,6);R[L,8:11]=np.round(W[inv]*127).astype('i1').view(np.uint8).reshape(-1,3);b[o:o+lip['v']*20]=R.tobytes()
j['cowl']=1;hd=json.dumps(j,separators=(',',':')).encode();hd+=b' '*(-(len(hd)+4)%4);open(F,'wb').write(struct.pack('<I',len(hd))+hd+bytes(b[base:]))
