# Fan, Nabe und Blindscheiben der Quellmodelle entfernen: fan.js baut Schaufeln, Nabe und Leitschaufeln zur Laufzeit je Triebwerksmuster; runde Gondeln beim A380 (Kanten mit großem Normalenwinkel gekrümmt teilen)
import sys;sys.path.insert(0,'/home/claude/conv')
from binio import *
def pn(m,s,lim):
    """PN-Dreiecke: nur Kanten teilen, deren Normalen mehr als lim Grad auseinanderliegen"""
    V,I=m['V'],m['I'];P=V['p'][:,:3].astype(float);N=V['n'][:,:3]/127.;N=N/np.maximum(np.linalg.norm(N,axis=1),1e-6)[:,None];c=np.cos(np.radians(lim));nv=[];mem={};n=len(V);O=[]
    def mid(a,b):
        q=(min(a,b),max(a,b))
        if q in mem:return mem[q]
        d=(N[a]*N[b]).sum()
        if d>c or d<.25:mem[q]=-1;return -1
        a,b=q;e=P[b]-P[a];x=(P[a]+P[b])/2-((e@N[b])*N[b]-(e@N[a])*N[a])/8;t=N[a]+N[b];t/=np.linalg.norm(t);r=np.zeros((),D);r['p'][:3]=np.round(x);r['n'][:3]=np.round(t*127);r['c']=np.round((V[a]['c'].astype(float)+V[b]['c'])/2);r['t']=np.round((V[a]['t'].astype(float)+V[b]['t'])/2);nv.append(r);mem[q]=n+len(nv)-1;return mem[q]
    for t in I:
        a,b,d=t;x,y,z=mid(a,b),mid(b,d),mid(d,a);k=(x>=0)+(y>=0)+(z>=0)
        if k==0:O.append(t)
        elif k==3:O+=[(a,x,z),(x,b,y),(z,y,d),(x,y,z)]
        else:
            L=[a]+([x] if x>=0 else [])+[b]+([y] if y>=0 else [])+[d]+([z] if z>=0 else [])
            s0=next(i for i,v in enumerate(L) if v>=n);L=L[s0:]+L[:s0]
            for i in range(1,len(L)-1):O.append((L[0],L[i],L[i+1]))
    m['V']=np.concatenate([V,np.array(nv,D)]) if nv else V;m['I']=np.array(O)
OUT_=[(-10.27,1.60),(-10.245,1.655),(-10.17,1.705),(-10.05,1.745),(-9.9,1.778),(-9.74,1.803)];COWL=[(-9.74,1.803),(-9.4,1.857),(-9.0,1.897),(-8.5,1.927),(-8.0,1.944),(-7.4,1.935),(-6.8,1.907),(-6.53,1.888)]
REVC=[(-6.52,1.887),(-6.2,1.868),(-5.7,1.82),(-5.2,1.762),(-4.7,1.672),(-4.3,1.56),(-4.13,1.5)];NOZ=[(-4.13,1.5),(-4.125,1.485),(-4.4,1.482),(-5.0,1.505),(-5.8,1.525)];LIPI=[(-10.27,1.60),(-10.25,1.553),(-10.18,1.513),(-10.05,1.482),(-9.85,1.466),(-9.7,1.463)];DUCT=[(-9.7,1.463),(-9.2,1.467),(-8.52,1.472)]
def lathe(L,cx,dz,dy,inn,rgb,M=56):
    """Drehfläche um die leicht geneigte Triebwerksachse des A380"""
    L=np.array(L);a=np.linspace(0,2*np.pi,M+1);z=L[:,0];d=np.gradient(L,axis=0);d/=np.linalg.norm(d,axis=1)[:,None];nr,nz=d[:,0],-d[:,1]
    if (nr.mean()<0)!=inn:nr,nz=-nr,-nz
    P=np.stack([cx+L[:,1:2]*np.cos(a),(-2.83-.035*(z+8)+dy)[:,None]+L[:,1:2]*np.sin(a),np.repeat(z[:,None]+dz,M+1,1)],2);N=np.stack([nr[:,None]*np.cos(a),nr[:,None]*np.sin(a),np.repeat(nz[:,None],M+1,1)],2)
    V=np.zeros(P.shape[0]*(M+1),D);V['p'][:,:3]=np.round(P.reshape(-1,3)/s);V['n'][:,:3]=np.round(N.reshape(-1,3)*127);V['c'][:,:3]=rgb;V['c'][:,3]=np.repeat(np.linspace(215,90,len(L)),M+1) if inn else 240;V['t']=32768;i,j=np.meshgrid(np.arange(len(L)-1),np.arange(M),indexing='ij');q=(i*(M+1)+j).ravel();F=np.concatenate([np.column_stack([q,q+1,q+M+1]),np.column_stack([q+1,q+M+2,q+M+1])]);p=P.reshape(-1,3);f=(np.cross(p[F[:,1]]-p[F[:,0]],p[F[:,2]]-p[F[:,0]])*N.reshape(-1,3)[F[:,0]]).sum(1)<0;F[f]=F[f][:,::-1];return V,F
def a380(h,M):
    from PIL import Image
    im=np.asarray(Image.open(R+'a388_fwwdd.webp').convert('L').resize((512,512),Image.BOX)).astype(float);dt=np.asarray(Image.open(R+'a388_det.webp').convert('RGB').resize((512,512),Image.BOX)).astype(float);from scipy.ndimage import uniform_filter as uf
    q=uf(im,13)-6*(np.sqrt(np.maximum(uf(im**2,13)-uf(im,13)**2,0))+np.sqrt(np.maximum(uf(dt[...,1]**2,13)-uf(dt[...,1],13)**2,0))+uf(dt[...,0],13));q[:8]=q[-8:]=-999;q[:,:8]=q[:,-8:]=-999;y,x=np.unravel_index(q.argmax(),q.shape);uv=[float((x+.5)/512),float(1-(y+.5)/512),1e-5,1e-5];print('heller Punkt',uv,im[y,x])
    st=next(m['n'] for m in h['mesh'] if m['e'] and not h['nodes'][m['n']]['a']);rv={np.sign(m['e']):m['n'] for m in h['mesh'] if m['e'] and any(a['s']=='rev' for a in h['nodes'][m['n']]['a'])}
    for e,cx,dz,dy in((14.9,14.865,0,0),(-14.9,-14.865,0,0),(25.7,25.435,8.28,.99),(-25.7,-25.435,8.28,.99)):
        n2=rv[np.sign(e)] if abs(e)<20 else st
        for L,inn,t,mm,n,c,u in((OUT_,0,None,'m',st,225,None),(LIPI,1,None,'m',st,225,None),(DUCT,1,None,'p',st,150,None),(COWL,0,'a388_fwwdd.webp','p',st,250,uv),(REVC,0,'a388_fwwdd.webp','p',n2,250,uv),(NOZ,1,None,'m',n2,120,None)):
            V,F=lathe(L,cx,dz,dy,inn,c);M.append(dict(t=t,m=mm,d=0,g=0,e=e,w=0,n=n,u=u or [0,0,1,1],V=V,I=F))
if __name__=='__main__':
    for k in sys.argv[1:] or ['a320','a20n','a21n','b738','b38m','b744','b789','a388']:
        h=load(k);s=h['s']
        if h.get('nofan'):print(k,'schon erledigt');continue
        n0=sum(len(m['I']) for m in h['mesh']);M=[]
        for m in h['mesh']:
            if any(a['s']=='fan' for a in h['nodes'][m['n']]['a']):continue
            P=m['V']['p'][:,:3]*s
            if k=='a388' and m['e'] and (m['g'] or m['t'] is None and m['m']=='d' or m['t']=='a388_rrfan.webp'):continue
            if k=='b38m' and m['e'] and m['m']=='d':continue
            if k=='a388' and m['e'] and (m['m']=='m' and np.ptp(P[:,2])<.7 or 'fwwdd' in (m['t'] or '')):
                continue
            if k=='a388' and m['e'] and m['m'] in 'pm':pn(m,s,14)
            M.append(m)
        if k=='a388':a380(h,M)
        h['mesh']=M;h['nofan']=1;save(k,h);print(k,n0,'->',sum(len(m['I']) for m in M))
