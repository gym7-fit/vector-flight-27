# Sharklets der A320-Familie und Blended Winglets der 737-800 neu aufbauen: Das Blatt des Quellmodells wird an der Flügelspitze abgeschnitten und
# durch eine geschlossene Fläche ersetzt. Die Flügelsehnenebene läuft in einem stetig gekrümmten Bogen (Neigung als weiche S-Kurve über der Bogenlänge) in das
# gerade Blatt über; Vorder- und Hinterkante sind durchgehende Kurven ohne Knick, das Profil geht vom gemessenen Schnitt in ein schlankes symmetrisches über.
# Mehrfach aufrufbar (h['shark']). Nach jedem Lauf von neo.py / export.py neu aufrufen, dann pack.py. Maße: Spannweite 35,80 m, Blatthöhe rund 2,4 m.
import sys,math,numpy as np;sys.path.insert(0,'/home/claude/conv')
from binio import *;from PIL import Image
# xc Schnitt, s0 gerades Stück bis zum Bogenbeginn, cant Neigung aus der Senkrechten, xt/yt Oberkante, le/te [Steigung an der Wurzel, z oben, Steigung oben]
A=dict(tex='fusemain',cut=lambda m:m['m']=='p' or m.get('g'),xc=16.33,s0=.38,cant=7,xt=17.885,yt=3.03,le=(.52,6.36,.93),te=(.33,6.93,.52),lens=(.12,.62),col=None)
C={'a320':A,'a20n':A,'a21n':A,'b738':dict(tex='737800',cut=lambda m:not m.get('g'),xc=16.9,s0=.02,cant=10,xt=17.87,yt=2.66,le=(.28,6.2,.78),te=(.3,6.66,.42),lens=None)}
def prof(seg):
    """gemessener Flügelschnitt: obere und untere Hüllkurve über der Sehne"""
    q=np.concatenate([seg[:,0]*(1-t)+seg[:,1]*t for t in np.linspace(0,1,9)]);z0,z1=q[:,1].min(),q[:,1].max();c=z1-z0;T=(1-np.cos(np.linspace(0,np.pi,15)))/2;u=[];l=[]
    for t in T:
        w=q[abs(q[:,1]-z0-t*c)<max(.012,.02*c)];u.append(w[:,0].max() if len(w) else np.nan);l.append(w[:,0].min() if len(w) else np.nan)
    f=lambda a:np.interp(T,T[~np.isnan(a)],a[~np.isnan(a)]);u,l=f(np.array(u)),f(np.array(l));m=(u[0]+l[0])/2;u[0]=l[0]=m;e=(u[-1]+l[-1])/2;u[-1],l[-1]=e+.003,e-.003;return T,u,l,z0,z1
her=lambda a,sa,b,sb,t,L:(2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*L*sa+(-2*t**3+3*t*t)*b+(t**3-t*t)*L*sb
sst=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
for k in sys.argv[1:] or C:
    h=load(k);c=C[k];s=h['s']
    if h.get('shark'):print(k,'schon neu aufgebaut');continue
    tn=next(m['t'] for m in h['mesh'] if m['t'] and c['tex'] in m['t'])
    # gleichmäßig helle Stelle der Bemalung ohne Fenster und Linien
    im=np.asarray(Image.open(R+tn).convert('L').resize((512,512),Image.BOX)).astype(float);dt=np.asarray(Image.open(R+k+'_det.webp').convert('RGB').resize((512,512),Image.BOX)).astype(float);from scipy.ndimage import uniform_filter as uf
    sd_=np.sqrt(np.maximum(uf(im**2,13)-uf(im,13)**2,0))+np.sqrt(np.maximum(uf(dt[...,1]**2,13)-uf(dt[...,1],13)**2,0))+uf(dt[...,0],13);q=uf(im,13)-6*sd_;q[:8]=q[-8:]=-999;q[:,:8]=q[:,-8:]=-999;py,px=np.unravel_index(q.argmax(),q.shape);uv=((px+.5)/512,1-(py+.5)/512);print(k,'heller Punkt',uv,im[py,px])
    flip=True
    VV=[];II=[];GV=[];GI=[];nv=0;ng=0;fix=[j for j,m in enumerate(h['mesh']) if not h['nodes'][m['n']]['a'] and c['cut'](m)]
    for sd in(1,-1):
        S=[];col=[]
        for j in fix:
            m=h['mesh'][j];P=m['V']['p'];
            if k=='b738' and P[:,0].__abs__().max()*s<c['xc']:continue
            g=(P[:,0]*s*sd>c['xc']+.1)&(P[:,2]*s<9);col.append(m['V']['c'][g][:,:3]) if m['t']==tn else 0;S.append(clip(m,s,sd,c['xc']))
        S=np.concatenate(S);T,yu,yl,z0,z1=prof(S);col=np.median(np.concatenate(col),0);y0=(yu.mean()+yl.mean())/2;ch0=z1-z0
        sl=.085 if k!='b738' else .1;th0=math.atan(sl);th1=math.radians(90-c['cant'])
        def path(La,Lb,n=1600):
            S_=np.linspace(0,c['s0']+La+Lb,n);th=th0+(th1-th0)*sst((S_-c['s0'])/La);d=np.diff(S_);mx=lambda f:np.r_[0,np.cumsum((f[1:]+f[:-1])/2*d)];return S_,th,c['xc']+mx(np.cos(th)),y0+mx(np.sin(th))
        La,Lb=1.3,1.6
        for _ in range(40):
            f=lambda a,b:np.array([path(a,b)[2][-1]-c['xt'],path(a,b)[3][-1]-c['yt']]);F=f(La,Lb);J=np.column_stack([(f(La+.01,Lb)-F)/.01,(f(La,Lb+.01)-F)/.01]);d=np.linalg.solve(J,-F);La+=np.clip(d[0],-.3,.3);Lb+=np.clip(d[1],-.3,.3)
            if abs(F).max()<1e-5:break
        S_,th,X,Y=path(La,Lb);L=S_[-1];rmin=La/(1.5*(th1-th0))
        st=np.unique(np.round(np.r_[0,c['s0']*.5,c['s0']+La*np.linspace(0,1,13),c['s0']+La+Lb*np.array([.12,.25,.4,.55,.7,.82]),L-.3*np.array([.8,.6,.42,.27,.15,.07,.02,0])],5));st=st[st<=L+1e-9];J=c['s0']+La*.16
        st=np.sort(np.r_[st,J-.014,J-.005,J+.005,J+.014]);dark=abs(st-J)<.006
        def surf(a,off=0.):# Querschnitte an den Bogenlängen a: Ring oben HK -> VK -> unten HK
            t=a/L;le=her(z0,c['le'][0],c['le'][1],c['le'][2],t,L);te=her(z1,c['te'][0],c['te'][1],c['te'][2],t,L);u=np.clip((a-(L-.3))/.3,0,1);r=1-np.sqrt(np.maximum(1-u*u,0));le=le+r*(te-le)*.55;te=te-r*.05;cc=te-le;x=np.interp(a,S_,X);y=np.interp(a,S_,Y);q=np.interp(a,S_,th);b=sst((a-c['s0']*.5)/(La*1.1))[:,None]
            na=.085*5*(.2969*np.sqrt(T)-.126*T-.3516*T**2+.2843*T**3-.1036*T**4)+.003*T;up=(yu-y0)[None]/ch0*(1-b)+na*b;lo=(yl-y0)[None]/ch0*(1-b)-na*b;f=(cc*np.sqrt(np.maximum(1-u**2.4,0)))[:,None]
            o=np.concatenate([(up*f+off)[:,::-1],(lo*f-off)[:,1:]],1);tt=np.r_[T[::-1],T[1:]];zz=le[:,None]+tt*cc[:,None];return np.stack([x[:,None]-np.sin(q)[:,None]*o,y[:,None]+np.cos(q)[:,None]*o,zz],2)
        def mesh(P,n0,rgb,ao=None):# Gitter -> Eckpunkte mit Flächennormalen
            a=np.gradient(P,axis=0);b=np.gradient(P,axis=1);N=np.cross(a,b);l=np.linalg.norm(N,axis=2,keepdims=True);N=N/np.maximum(l,1e-9);bad=l[...,0]<1e-7
            if bad.any():
                for i in range(len(P)):
                    if bad[i].any() and i:N[i][bad[i]]=N[i-1][bad[i]]
            cen=P.mean(1,keepdims=True)
            if ((P-cen)*N).sum()<0:N=-N
            r,w=P.shape[:2];V=np.zeros(r*w,D);Q=P.reshape(-1,3)*[sd,1,1];V['p'][:,:3]=np.round(Q/s);V['n'][:,:3]=np.round(N.reshape(-1,3)*[sd,1,1]*127);V['c'][:,:3]=rgb.reshape(-1,1)*np.ones(3) if rgb.ndim<3 else rgb.reshape(-1,3);V['c'][:,3]=250;I=[]
            i,j=np.meshgrid(np.arange(r-1),np.arange(w-1),indexing='ij');a_=(i*w+j).ravel();F=np.concatenate([np.column_stack([a_,a_+1,a_+w]),np.column_stack([a_+1,a_+w+1,a_+w])])
            fn=np.cross(Q[F[:,1]]-Q[F[:,0]],Q[F[:,2]]-Q[F[:,0]]);F=F[np.linalg.norm(fn,axis=1)>1e-9]
            fn=np.cross(Q[F[:,1]]-Q[F[:,0]],Q[F[:,2]]-Q[F[:,0]]);NN=N.reshape(-1,3)*[sd,1,1];f=(fn*NN[F[:,0]]).sum(1)<0;F[f]=F[f][:,::-1];return V,F+n0
        P=surf(st);rgb=np.repeat(col[None,None],P.shape[0],0).repeat(P.shape[1],1).astype(float);rgb[dark]*=.45;V,F=mesh(P,nv,rgb);V['t']=32768;VV.append(V);II.append(F);nv+=len(V)
        # Ableiter an der Hinterkante: schlanke Nadeln nach hinten
        tt=surf(np.array([c['s0']+La*.35,c['s0']+La*.8]+[c['s0']+La+Lb*f for f in(.2,.5,.8)]))
        for p in tt:
            e=(p[0]+p[-1])/2;q=np.array([[0,.005,-.03],[.005,-.004,-.03],[-.005,-.004,-.03],[0,0,.17]])+e;V=np.zeros(4,D);V['p'][:,:3]=np.round(q*[sd,1,1]/s);V['n'][:,:3]=[[0,127,0],[90,-90,0],[-90,-90,0],[0,0,127]];V['c']=[40,42,44,230];F=np.array([[0,1,3],[1,2,3],[2,0,3],[1,0,3],[2,1,3],[0,2,3]]);VV.append(V);II.append(F+nv);nv+=4
        if c['lens']:# Abdeckung von Positionslicht und Blitzer in der Vorderkante
            a=np.linspace(c['lens'][0],c['lens'][1],9);G=surf(a,.0025);w=G.shape[1]//2;G=G[:,w-5:w+6];G[:,5,2]-=.003;V,F=mesh(G,ng,np.full(G.shape[:2],30.));GV.append(V);GI.append(F);ng+=len(V)
        le=surf(np.array([c['lens'][0]+.14,c['lens'][1]-.1]) if c['lens'] else np.array([.06,.1]))[:,len(T)-1]
        print(k,'rechts' if sd>0 else 'links','Sehne %.2f Bogenlänge %.2f kleinster Radius %.2f Blatt %.2f'%(ch0,La,rmin,Lb),'Dicke Wurzel %.3f'%(yu-yl).max(),'max x %.3f y %.3f'%(P[...,0].max(),P[...,1].max()),'Leuchten (FG-Achsen)',[[round(p[2]-h['ex']['sh'][1],2),round(p[0],2),round(p[1]-h['ex']['sh'][0]-0,2)] for p in le],h['ex']['sh'])
    n0=next(m['n'] for m in h['mesh'] if not h['nodes'][m['n']]['a'] and m['t']==tn)
    h['mesh'].append(dict(t=tn,m='p',d=0,g=0,e=0,w=0,n=n0,u=[uv[0],uv[1],1e-5,1e-5],V=np.concatenate(VV),I=np.concatenate(II)))
    if GV:h['mesh'].append(dict(t=None,m='p',d=0,g=1,e=0,w=0,n=n0,u=[0,0,1,1],V=np.concatenate(GV),I=np.concatenate(GI)))
    h['shark']=2;save(k,h);print(k,'Dreiecke jetzt',sum(len(m['I']) for m in h['mesh']))
