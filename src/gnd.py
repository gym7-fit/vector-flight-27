# Rollwege, Vorfelder, Markierungen, Lichter und Schilder aus apt.dat (X-Plane/FlightGear, GPL)
import json,math,struct,re,sys,os,numpy as np,cv2
import mapbox_earcut as ec
sys.path.insert(0,'/home/claude/conv');from stg import APD
OUT='/home/claude/raw/gnd/';os.makedirs(OUT,exist_ok=True);A=json.load(open('/home/claude/raw/apt_sel.json'))
SF=['KSFO','','','','28R',[['10L','28R',37.628742,-122.39341,37.613538,-122.35716,61,0,91,1.5,4,0],['10R','28L',37.626298,-122.393124,37.61172,-122.358367,61,0,91,1.8,4,0],['01L','19R',37.607898,-122.38295,37.626476,-122.37063,61,197,0,3,2.7,0],['01R','19L',37.606333,-122.381061,37.627346,-122.367124,61,171,0,3.7,3,0]]]
WID={1:.3,2:.3,3:.45,4:2.1,5:.9,6:2.1,7:1.5,8:.45,9:.9,20:.3,21:1.0,22:.3}
def conv(a):
    k=a[0];r=a[5][0];b0=(r[2]+r[4])/2;l0=(r[3]+r[5])/2;s0=math.sin(math.radians(b0));RN=6378137/math.sqrt(1-.00669438*s0*s0);RM=6378137*(1-.00669438)/(1-.00669438*s0*s0)**1.5
    xy=lambda b,l:np.array([math.radians(l-l0)*RN*math.cos(math.radians(b0)),-math.radians(b-b0)*RM])
    RW=[(xy(q[2],q[3]),xy(q[4],q[5]),q[6]/2) for q in a[5]]
    def rd(p):
        d=1e9
        for u,v,w in RW:t=np.clip(np.dot(p-u,v-u)/np.dot(v-u,v-u),0,1);d=min(d,np.linalg.norm(u+(v-u)*t-p)-w)
        return d
    feats=[];cur=None;signs=[];ws=[]
    for l in A[k]:
        t=l.split();c=t[0]
        if c=='110':cur=dict(t='p',s=int(t[1]),L=[[]]);feats.append(cur)
        elif c=='120':cur=dict(t='l',s=0,L=[[]]);feats.append(cur)
        elif c=='130':cur=None
        elif c in('111','112','113','114','115','116') and cur is not None:
            p=xy(float(t[1]),float(t[2]));ct=xy(float(t[3]),float(t[4])) if c in('112','114','116') else None;e=[int(float(v)) for v in t[5 if ct is not None else 3:]]
            cur['L'][-1].append((p,ct,next((v for v in e if v<100),0),next((v for v in e if v>100),0)))
            if c in('113','114'):cur['L'][-1].append('z');cur['L'].append([])
            if c in('115','116'):cur['L'].append([])
        elif c=='20':signs.append((xy(float(t[1]),float(t[2])),float(t[3]),int(t[5]),t[6]))
        elif c=='19':ws.append(xy(float(t[1]),float(t[2])))
    def seg(n,m):
        a,ca,*_=n;b,cb,*_=m;cb=None if cb is None else 2*b-cb;L=np.linalg.norm(b-a)
        if L<.01:return [b]
        if ca is None and cb is None:return [b]
        N=int(np.clip(L/5,4,24));T=(np.arange(N)+1)/N
        if ca is not None and cb is not None:return [(1-t)**3*a+3*(1-t)**2*t*ca+3*(1-t)*t*t*cb+t**3*b for t in T]
        q=ca if ca is not None else cb;return [(1-t)**2*a+2*(1-t)*t*q+t*t*b for t in T]
    PV=[];LN=[];LT=[];im=None
    def strip(P,ty):
        bd=50<ty<60;q=ty-50 if bd else ty
        if q not in WID or len(P)<2:return
        P=np.array(P);d=np.linalg.norm(np.diff(P,axis=0),axis=1);P=P[np.r_[True,d>.02]]
        if len(P)<2:return
        if q==4:
            m=P[len(P)//2];t=P[-1]-P[0];n=np.array([-t[1],t[0]])/max(1e-6,np.linalg.norm(t))
            if rd(m+n*3)>rd(m-n*3):P=P[::-1]      # gestrichelte Seite zeigt zur Bahn
        # lange Stücke teilen, damit sie dem Boden folgen
        Q=[P[0]]
        for u,v in zip(P[:-1],P[1:]):
            n=max(1,int(np.ceil(np.linalg.norm(v-u)/40)));Q+= [u+(v-u)*(i+1)/n for i in range(n)]
        P=np.array(Q);d=np.linalg.norm(np.diff(P,axis=0),axis=1);s=np.r_[0,np.cumsum(d)];t=np.diff(P,axis=0)/d[:,None];tt=np.vstack([t[:1],t[:-1]+t[1:],t[-1:]]);tt/=np.maximum(np.linalg.norm(tt,axis=1),1e-3)[:,None];n=np.stack([-tt[:,1],tt[:,0]],1)
        cs=np.r_[1,np.maximum((t[:-1]*tt[1:-1]).sum(1),.5),1];h=WID[q]/2+.35
        ty_=q+(50 if bd else 0);L=P-n*(h/cs)[:,None];R=P+n*(h/cs)[:,None]
        for i in range(len(P)-1):
            v=[(L[i],-h,s[i]),(R[i],h,s[i]),(R[i+1],h,s[i+1]),(L[i+1],-h,s[i+1])]
            for j in(0,1,2,0,2,3):LN.append((v[j][0][0],v[j][0][1],v[j][1],v[j][2],ty_))
    def lamps(P,c):
        st={101:15,107:15,105:15,108:15,102:30,106:30,103:3,104:3}.get(c)
        if not st or len(P)<2:return
        P=np.array(P);d=np.linalg.norm(np.diff(P,axis=0),axis=1);s=np.r_[0,np.cumsum(d)];n=int(s[-1]/st)
        if st==15 and len(P)>4:st=7.5;n=int(s[-1]/st)
        n=max(n,1)
        for i in range(n+1):
            u=s[-1]*i/n;x=np.interp(u,s,P[:,0]);z=np.interp(u,s,P[:,1]);LT.append((x,z,{101:0,107:0,102:1,103:2,104:2,106:4}.get(c,0 if i%2 else 2)))
    for f in feats:
        rings=[]
        for L in f['L']:
            cl='z' in [q if isinstance(q,str) else '' for q in L];N=[q for q in L if not isinstance(q,str)]
            if len(N)<2:continue
            pairs=list(zip(N,N[1:]+([N[0]] if cl else [])));R=[N[0][0]];
            # Abschnitte gleicher Linien- und Lichtart
            for w,fn in((2,strip),(3,lamps)):
                run=[];cv=0
                for n,m in pairs:
                    v=n[w]
                    if v!=cv:
                        if cv:fn(run,cv)
                        run=[n[0]];cv=v
                    if v:run+=seg(n,m)
                if cv:fn(run,cv)
            if f['t']=='p':
                for n,m in pairs:R+=seg(n,m)
                R=np.array(R);R=R[np.r_[True,np.linalg.norm(np.diff(R,axis=0),axis=1)>.05]]
                if len(R)>1 and np.linalg.norm(R[0]-R[-1])<.05:R=R[:-1]
                if len(R)>2:rings.append(R)
        if f['t']=='p' and rings and f['s'] in(1,2,11) or f['t']=='p' and rings and f['s']>=20:
            V=np.concatenate(rings);I=ec.triangulate_float64(V.astype(np.float64),np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1,3);T=[V[i] for i in I];o=[]
            while T:
                q=T.pop();e=[np.linalg.norm(q[1]-q[0]),np.linalg.norm(q[2]-q[1]),np.linalg.norm(q[0]-q[2])];j=int(np.argmax(e))
                if e[j]>90:m=(q[j]+q[(j+1)%3])/2;T+=[np.array([q[j],m,q[(j+2)%3]]),np.array([m,q[(j+1)%3],q[(j+2)%3]])]
                else:o.append(q)
            con=2 if f['s']==2 or f['s']>=50 else 1
            for q in o:
                if (q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[1][1]-q[0][1])*(q[2][0]-q[0][0])>0:q=q[::-1]
                for p in q:PV.append((p[0],p[1],con))
    pv=np.array(PV,'<f4').reshape(-1,3);ln=np.array(LN,'<f4').reshape(-1,5);lt=np.array(sorted(set((round(x,1),round(z,1),c) for x,z,c in LT)),'<f4').reshape(-1,3)
    u,inv=np.unique(pv,axis=0,return_inverse=True);u2,inv2=np.unique(ln,axis=0,return_inverse=True)
    h=dict(lat=b0,lon=l0,sg=[[round(float(p[0]),1),round(float(p[1]),1),round(b,1),z,t] for p,b,z,t in signs],ws=[[round(float(p[0]),1),round(float(p[1]),1)] for p in ws])
    buf=b'';
    for n,a_ in(('pv',u.astype('<f4')),('pi',inv.reshape(-1).astype('<u4')),('ln',u2.astype('<f4')),('li',inv2.reshape(-1).astype('<u4')),('lt',lt)):h[n]=[len(buf),a_.size];buf+=a_.tobytes()
    hj=json.dumps(dict(h,tex={}),separators=(',',':')).encode();hj+=b' '*(-(len(hj)+4)%4);raw=struct.pack('<I',len(hj))+hj+buf;open(OUT+'gd_'+k+'.raw','wb').write(raw);import zlib
    print(k,'Flächen',len(pv)//3,'Linien',len(ln)//6,'Lichter',len(lt),'Schilder',len(signs),round(len(zlib.compress(raw,9))/1e6,2),'MB')
    if k in('EDDF','EDDM','EDDH','KSFO'):
        S=4;I=np.full((2000,2000,3),60,np.uint8);c=1000;g=lambda q:np.round((q+[0,0])/S+c).astype(int)
        for t in pv.reshape(-1,3,3):cv2.fillConvexPoly(I,g(t[:,:2]),(120,120,120) if t[0,2]==1 else (165,165,165))
        for t in ln.reshape(-1,3,5):cv2.polylines(I,[g(t[:,:2])],True,(0,220,255) if t[0,4]%50<20 else (255,255,255))
        for x,z,q in lt:cv2.circle(I,tuple(g(np.array([x,z]))),1,[(0,255,0),(255,80,0),(0,140,255),0,(0,0,255)][int(q)],-1)
        cv2.imwrite(f'/tmp/g_{k}.png',I)
for a in APD+[SF]:
    if len(sys.argv)<2 or a[0] in sys.argv:conv(a)
