import sys;from build import *
from PIL import ImageDraw,ImageFont
from scipy import ndimage as ndi
CS={'a320':.72,'b738':.72,'b744':.72,'a388':.72,'c172':.27}
POSE={# Hauptrad-x, Räder unten (statisch), H, mz
'a320':(-1.13,-3.34,3.75,1.25),'b738':(.29,-2.75,3.35,1.35),'b744':(3.77,-5.16,5.6,2.4),'a388':(12.22,-8.85,6.1,2.4),'c172':(.59,-1.30,1.32,.32)}
LIV={# Farben, Diagonale (x bei z=0, Steigung), Leitwerk ab z, Titel (x0,x1,z0,z1)
'a320':((12,72,140),(24,160,190),(9.3,1.05),2.95,'A320',(-10.6,-6.3,1.42,2.35)),
'b738':((168,24,38),(240,150,40),(9.0,1.05),2.9,'737-800',(-11.6,-5.6,1.45,2.3)),
'b744':((20,44,108),(120,170,215),(22.5,1.0),4.6,'747-400',(1.5,9,1.5,2.6)),
'a388':((8,92,72),(222,178,70),(29.5,1.0),1.9,'A380',(-14.5,-8,-2.75,-1.55)),'c172':None}
def alpha_over(b,o,a):return b*(1-a[...,None])+o*a[...,None]
def clean(k,im):
    a=im.astype(np.float32)
    mx,mn=a.max(2),a.min(2);sat=(mx-mn)/np.maximum(mx,1);lum=a.mean(2)
    if k=='a320':
        h,w=lum.shape;yy,xx=np.mgrid[:h,:w]/w
        col=[(173,178,122),(139,128,89),(165,152,113),(102,140,165),(199,171,122),(170,150,105),(125,130,95),(152,155,110),(140,140,92)]
        prim=(sat>.13)&((a[...,0]>a[...,2]*1.08)|(a[...,2]>a[...,0]*1.2))&~((a[...,0]>a[...,1]*1.5)&(sat>.5))
        fus=yy<.44
        # große schwarze Verbundflächen (Radom, Verkleidung) -> weiß
        dark=(lum<40);lab,n=ndi.label(dark&fus);sz=ndi.sum(np.ones_like(lum),lab,range(n+1));big=np.isin(lab,np.where(sz>4000*(w/4096)**2)[0])&(lab>0)
        tailbig=(~fus)&(xx>.76)&(yy>.42)&(yy<.65)&(xx<.99)
        ref=ndi.maximum_filter(lum,size=int(w/4096*25));det=np.clip(lum/np.maximum(ref,1),0,1)
        out=a.copy();m=ndi.binary_dilation(prim,iterations=2)
        whi=np.array([243,245,246.]);gry=np.array([176,182,187.])
        for z,c in((fus,whi),(~fus,gry)):
            q=m&z;out[q]=(c*np.clip(det[q],.35,1)[:,None])
        out[big]=whi;out[ndi.binary_dilation(big,iterations=3)&fus&(sat<.6)&(lum<200)]=whi
        out[tailbig]=whi
        # Kennung N680AW und Farbgrenzen überdecken
        for x0,x1,y0,y1 in((.638,.70,.108,.125),(.638,.70,.306,.324)):
            q=(xx>x0)&(xx<x1)&(yy>y0)&(yy<y1);out[q]=whi
        L=out.mean(2);S2=(out.max(2)-out.min(2))/np.maximum(out.max(2),1);q=fus&(S2<.2)&(L>95);out[q]=out[q]*.35+whi*.65
        d=np.array(Image.open(H+'legoboyvdlp/a320-family/Models/Liveries/fuselage-dirt.png').resize((w,h),Image.LANCZOS)).astype(np.float32);out=alpha_over(out,d[...,:3],d[...,3]/255*.55)
        return out
    if k=='b738':
        b=(a[...,2]>a[...,0]*1.12)&(sat>.12);out=a.copy();out[ndi.binary_dilation(b,iterations=2)]=(240,243,245);
        near=ndi.binary_dilation(b,iterations=9);g=near&(lum>120)&(sat<.12);out[g]=np.maximum(out[g],236);gr=(lum>222)&(sat<.06);out[gr]=(241,243,244);yy=np.mgrid[:lum.shape[0],:lum.shape[1]][0]/lum.shape[0];L=out.mean(2);S2=(out.max(2)-out.min(2))/np.maximum(out.max(2),1);q=(yy<.33)&(S2<.2)&(L>150);out[q]=out[q]*.2+np.array([240,243,245.])*.8;return out
    if k in('b744','a388','b789'):return a
    return a
def posmap(ps,texname,W,Ht):
    P=np.full((Ht,W,3),np.nan,np.float32)
    for p in ps:
        if not p['tex'] or os.path.basename(p['tex'])!=texname:continue
        v=p['v']
        for f,m,R in p['s']:
            for i in range(1,len(R)-1):
                T=[R[0],R[i],R[i+1]];uv=np.array([[t[1]*p['rep'][0]+p['off'][0],1-(t[2]*p['rep'][1]+p['off'][1])] for t in T])*[W,Ht]
                X=v[[t[0] for t in T]]
                x0,y0=np.floor(uv.min(0)-1.5).astype(int);x1,y1=np.ceil(uv.max(0)+1.5).astype(int);x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,W-1),min(y1,Ht-1)
                if x1<x0 or y1<y0 or (x1-x0)*(y1-y0)>4e6:continue
                gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5);d=(uv[1,1]-uv[2,1])*(uv[0,0]-uv[2,0])+(uv[2,0]-uv[1,0])*(uv[0,1]-uv[2,1])
                if abs(d)<1e-6:continue
                a=((uv[1,1]-uv[2,1])*(gx-uv[2,0])+(uv[2,0]-uv[1,0])*(gy-uv[2,1]))/d;b=((uv[2,1]-uv[0,1])*(gx-uv[2,0])+(uv[0,0]-uv[2,0])*(gy-uv[2,1]))/d;c=1-a-b
                L=max(np.abs(uv[1]-uv[0]).max(),np.abs(uv[2]-uv[0]).max(),1);e=-min(.5,1.6/L);q=(a>=e)&(b>=e)&(c>=e)
                P[y0:y1+1,x0:x1+1][q]=(a[...,None]*X[0]+b[...,None]*X[1]+c[...,None]*X[2])[q]
    return P
def livery(k,out,P):
    c1,c2,(xd,sl),zt,ti,(xa,xb,za,zb)=LIV[k];x,y,z=[np.nan_to_num(P[...,i],nan=-999) for i in range(3)]
    hw=dict(a320=4,b738=3,b744=6,a388=6)[k];eng=np.abs(y)>hw
    L=dict(a320=(.0,),b738=(0,),b744=(0,),a388=(-2.4,))[k][0]
    e=x-(xd-(z-L)*sl*-1*-1);# Diagonale steigt nach hinten: oben weiter hinten beginnen lassen
    e=x-(xd+(z-L)*sl);k1=dict(a320=1.,b738=1.,b744=1.9,a388=1.9)[k]
    ok=(x>-900)&~eng
    ramp=lambda d,w=.05*k1:np.clip(d/w+.5,0,1)
    fin=(z>zt)&(x>xd-3*k1)&(np.abs(y)<.9*k1)
    base=out.mean(2,keepdims=True)/243.
    def paint(o,col,a):return o*(1-a[...,None])+np.array(col)*np.clip(base,0,1.04)*a[...,None]
    a1=ramp(e)*ramp(1.0*k1-e)*ok;a2=ramp(e-1.5*k1)*ok
    a1=np.where(fin,0,a1);a2=np.where(fin,1,a2)
    out=paint(out,c2,a1);out=paint(out,c1,a2)
    f=(z-zt)/(dict(a320=6,b738=7,b744=10,a388=13)[k]);s=fin&(np.abs(f-.32-.055*(x-xd-6*k1)/k1)<.035);out=paint(out,c2,s.astype(float));s=fin&(np.abs(f-.44-.055*(x-xd-6*k1)/k1)<.016);out=paint(out,(245,247,248),s.astype(float))
    F=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf' if os.path.exists('/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf') else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',220)
    bb=F.getbbox(ti);T=Image.new('L',(bb[2]-bb[0],bb[3]-bb[1]),0);ImageDraw.Draw(T).text((-bb[0],-bb[1]),ti,font=F,fill=255);T=np.array(T).astype(np.float32)/255
    w=(zb-za)*T.shape[1]/T.shape[0];u=(x-xa)/w;v=(zb-z)/(zb-za);u=np.where(y>0,1-u,u);q=(u>=0)&(u<1)&(v>=0)&(v<1)&~eng&(x>-900);m=np.zeros_like(x)
    m[q]=ndi.map_coordinates(T,[v[q]*(T.shape[0]-1),u[q]*(T.shape[1]-1)],order=1);out=paint(out,c1,m*.96);return out
p_={'pit':0}
def detail(k,o,P):
    # R: Fenster (nachts beleuchtet), G: Blechstöße als Relief
    L=o.mean(2);h,w=L.shape;y=np.nan_to_num(P[...,1]);z=np.nan_to_num(P[...,2],nan=-99);d=(L<128)&(np.abs(y)>1.2)&~np.isnan(P[...,0]);lab,n=ndi.label(d);sl=ndi.find_objects(lab);sz=ndi.sum(d,lab,range(1,n+1));E=np.zeros((h,w),np.float32);cand=[]
    for i,(q,a) in enumerate(zip(sl,sz)):
        hh,ww=q[0].stop-q[0].start,q[1].stop-q[1].start
        if 6<a<900 and .35<ww/hh<1.7 and hh<48:cand.append((i+1,float(np.median(z[q][lab[q]==i+1]))))
    zz=np.array([c[1] for c in cand]) if cand else np.zeros(1);keep=[c[0] for c in cand if (np.abs(zz-c[1])<.14).sum()>(50 if k!='a320' else 40)];E[np.isin(lab,keep)]=1;print('  Fenster',len(keep));E=ndi.gaussian_filter(E,.7)
    H_=np.clip(L-ndi.gaussian_filter(L,7),-60,30)*(ndi.gaussian_filter((L<70).astype(np.float32),5)<.05);G=np.clip(128+H_*1.6,0,255);Image.fromarray(np.dstack([E*255,G,np.zeros_like(G)]).astype(np.uint8)).resize((w//2,h//2),Image.LANCZOS).save(OUT+f'air/{k}_det.webp',quality=86)
def tex(k,ps,t,d):
    c=CF[k];n=os.path.basename(t);src=c.get('swap',{}).get(n);f=None
    for q in([H+c['root']+'/Models/'+src] if src else [os.path.join(d,t),os.path.join(d,n)]):
        if os.path.isfile(q):f=q;break
    if not f:print('  Textur fehlt',t);return None
    im=Image.open(f).convert('RGBA');name=f"{k}{'p' if p_['pit'] else ''}_{re.sub('[^a-z0-9]','',n.lower().rsplit('.',1)[0])}"
    A=np.array(im)
    if n==c['main_tex'] and LIV[k] and not p_['pit']:
        W=4096;Ht={'b789':4096,'a320':4096,'b738':4096,'b744':2048,'a388':2048}[k];im=im.resize((W,Ht),Image.LANCZOS);A=np.array(im);P=posmap(ps,n,W,Ht);o=clean(k,A[...,:3]);detail(k,o,P)
        # außerhalb der UV-Inseln auffüllen, gegen helle/dunkle Nähte beim Verkleinern
        hole=np.isnan(P[...,0]);i=ndi.distance_transform_edt(hole,return_distances=False,return_indices=True);o=o[i[0],i[1]]
        A=np.dstack([np.clip(o,0,255).astype(np.uint8),np.full((Ht,W),255,np.uint8)]);al=False;q=88
    else:
        al=False;q=88
        if k=='c172' and n in('fuselage.png','wing.png','tail.png'):
            hsv=cv2.cvtColor(A[...,:3],cv2.COLOR_RGB2HSV);txt=np.zeros(A.shape[:2],np.uint8);s=A.shape[0]/2048
            boxes=dict(fuselage=[(1310,280,1580,380),(295,1360,570,1460)],wing=[(130,90,300,560),(130,1480,300,1980)],tail=[(1100,60,1260,170),(920,270,1090,320),(190,900,300,990),(290,1100,450,1150)])[n[:-4]]
            for x0,y0,x1,y1 in boxes:
                r=A[int(y0*s):int(y1*s),int(x0*s):int(x1*s),:3].astype(int);g=np.array(r).max(2);b=ndi.uniform_filter(g.astype(float),61);txt[int(y0*s):int(y1*s),int(x0*s):int(x1*s)]=255*(g<np.percentile(g,75)-14)
            txt=cv2.dilate(txt,np.ones((7,7),np.uint8));A=np.dstack([cv2.inpaint(A[...,:3].copy(),txt,7,cv2.INPAINT_TELEA),A[...,3]])
        if p_['pit'] and (A[...,3]<128).mean()>.03:al=True
        if A[...,3].min()<250 and re.search('glass',n):al=True
        mx=p_['mx'] if p_.get('mx') else (1024 if 'Instruments' in d else 2048) if p_['pit'] else 512 if 'Instruments' in d else 2048
        if max(A.shape[:2])>mx:A=np.array(Image.fromarray(A).resize((mx*A.shape[1]//max(A.shape[:2]),mx*A.shape[0]//max(A.shape[:2])),Image.LANCZOS))
    Image.fromarray(A if al else A[...,:3]).save(OUT+'air/'+name+'.webp',quality=93 if p_['pit'] else q,method=5);return name+'.webp'
def tri(p):
    """Eckpunkte mit geglätteten Normalen (Knickwinkel)"""
    v=np.round(p['v'],5);_,w=np.unique(np.round(v,4),axis=0,return_inverse=True);w=w.reshape(-1);F=[];fn=[];cos=math.cos(math.radians(p['crease'] if p['crease'] else 42))
    for f,m,R in p['s']:
        if (f&15) not in(0,) or len(R)<3:continue
        X=v[[r[0] for r in R]];n=np.zeros(3)
        for i in range(len(X)):a,b=X[i],X[(i+1)%len(X)];n+=np.cross(a,b)
        L=np.linalg.norm(n)
        if L<1e-10:continue
        F.append((f,m,R));fn.append(n/L*L)
    if not F:return None
    fn=np.array(fn);un=fn/np.linalg.norm(fn,axis=1)[:,None];at=collections.defaultdict(list)
    for i,(f,m,R) in enumerate(F):
        for r in R:at[w[r[0]]].append(i)
    P=[];N=[];T=[];C=[];D=[]
    for i,(f,m,R) in enumerate(F):
        mt=p['mats'][m] if m<len(p['mats']) else {};rgb=mt.get('rgb',[1,1,1]);tr=mt.get('trans',[0])[0]
        ns=[]
        for r in R:
            if f&16:
                l=at[w[r[0]]];u=un[l];q=u@un[i]>=cos;n=fn[l][q].sum(0);z=np.linalg.norm(n);ns.append(n/z if z>1e-12 else un[i])
            else:ns.append(un[i])
        if p.get('nfix'):ns=[p['nfix'].get(tuple(np.round(v[r[0]],3)),z) for r,z in zip(R,ns)]
        for a in range(1,len(R)-1):
            for j in(0,a,a+1):
                r=R[j];P.append(v[r[0]]);N.append(ns[j]);T.append((r[1]*p['rep'][0]+p['off'][0],r[2]*p['rep'][1]+p['off'][1]));C.append((*rgb,1-tr))
            D.append(bool(f&32))
    return tuple(np.array(q) for q in(P,N,T,C,D))
def rund(P,N,T,C,D,tol=.0035,mx=3,bd=None):
    """Kanten dort teilen, wo die Rundung sichtbar abweicht, neue Punkte auf die gewölbte Fläche legen (PN-Dreiecke)"""
    for _ in range(mx):
        n=len(P)//3
        if n>60000:break
        K=np.unique(np.round(P,4),axis=0,return_inverse=True)[1].reshape(-1);e={}
        for c in range(3*n):
            t=c//3;d=t*3+(c+1)%3 if (c+1)%3 else t*3;d=t*3+((c-t*3)+1)%3;a,b=K[c],K[d];e.setdefault((min(a,b),max(a,b)),[]).append((c,d) if a<b else (d,c))
        M={}
        for k,l in e.items():
            if len(l)==1 and bd is not None and P[l[0][0]][0]<bd and P[l[0][1]][0]<bd:l=[l[0],l[0]]
            if len(l)!=2:continue
            (a,b),(c,d)=l
            if N[a]@N[c]<.995 or N[b]@N[d]<.995:continue
            L=np.linalg.norm(P[b]-P[a]);an=math.acos(max(-1,min(1,float(N[a]@N[b]))))
            if L*an/8<tol or an>1.3:continue
            v=P[b]-P[a];M[k]=(P[a]+P[b])/2+(N[b]*(v@N[b])-N[a]*(v@N[a]))/8
        if not M:break
        o=[[],[],[],[],[]]
        def em(q,dd):
            for z in q:
                for i in range(4):o[i].append(z[i])
            o[4].append(dd)
        for t in range(n):
            q=[(P[3*t+i],N[3*t+i],T[3*t+i],C[3*t+i]) for i in range(3)];m=[None]*3
            for i in range(3):
                a,b=K[3*t+i],K[3*t+(i+1)%3];g=M.get((min(a,b),max(a,b)))
                if g is not None:
                    r=q[(i+1)%3];nn=q[i][1]+r[1];nn=nn/np.linalg.norm(nn);v=r[0]-q[i][0];nn=nn-v*(2*(v@nn)/max(v@v,1e-12))*0;m[i]=(g,nn,(q[i][2]+r[2])/2,(q[i][3]+r[3])/2)
            c=sum(x is not None for x in m);A,B,Cc=q;dd=D[t]
            if c==0:em(q,dd)
            elif c==3:em([A,m[0],m[2]],dd);em([m[0],B,m[1]],dd);em([m[2],m[1],Cc],dd);em([m[0],m[1],m[2]],dd)
            elif c==1:
                i=[j for j in range(3) if m[j] is not None][0];a,b,cc=q[i],q[(i+1)%3],q[(i+2)%3];em([a,m[i],cc],dd);em([m[i],b,cc],dd)
            else:
                i=[j for j in range(3) if m[j] is None][0];a,b,cc=q[i],q[(i+1)%3],q[(i+2)%3];m1=m[(i+1)%3];m2=m[(i+2)%3];em([a,b,m1],dd);em([a,m1,m2],dd);em([m2,m1,cc],dd)
        P,N,T,C=[np.array(z) for z in o[:4]];D=np.array(o[4])
    return P,N,T,C,D
def bake_ao(P,N,I,rad):
    import trimesh;from trimesh.ray.ray_pyembree import RayMeshIntersector
    m=trimesh.Trimesh(P,I,process=False);r=RayMeshIntersector(m);rs=np.random.RandomState(1);n=40;ao=np.zeros(len(P));O=P+N*.03
    for j in range(n):
        d=rs.normal(size=P.shape);d/=np.linalg.norm(d,axis=1)[:,None];d=d+N*1.0001;d/=np.maximum(np.linalg.norm(d,axis=1),1e-6)[:,None]
        t=np.full(len(P),1e9);loc,ri,_=r.intersects_location(O,d,multiple_hits=False);t[ri]=np.linalg.norm(loc-O[ri],axis=1);ao+=np.clip(t/rad,0,1)**.6
    return ao/n
FG2T=np.array([[0,1,0],[0,0,1],[1,0,0.]])
def main(k,ps=None,out=None,rad=None):
    os.makedirs(OUT+'air',exist_ok=True);pit=bool(p_['pit']);ps=ps or build(k);out=out or k;xm,bot,Hh,mz=POSE[k];cs=CS[k]
    for p in ps:
        for a in p['A']:
            if a['s']!='comp':continue
            if k=='a388':
                m=p['v'].mean(0);a['k']=({0:.35}.get(0) if m[0]<-10 else .59 if abs(m[1])>4 else .06)/(.3125*cs)
            if k=='b744':a['k']=.46/(.3*cs) if p['v'].mean(0)[0]<-15 else 0
    sh=np.array([0,-Hh-bot,mz-xm]);TX={};G=collections.OrderedDict();chains={};cl=[]
    for p in ps:
        q=tri(p)
        if q is None:continue
        if not pit:q=rund(*q,**p.get('rund',{}))
        P,N,T,C,D=q;t=None
        if p['tex']:
            n=os.path.basename(p['tex'].replace('\\','/'))
            if n not in TX:TX[n]=tex(k,ps,p['tex'].replace('\\','/'),p['dir'])
            t=TX[n]
        nm=p['name'];A=[]
        for a in p['A']:
            if a['s']=='comp' and a['k']==0:continue
            b=dict(t={'rotate':'r','translate':'t','spin':'s'}[a['t']],s=a['s'],k=round(a['k'],5),f=round(a['f'],5),o=round(a['o'],4),x=[round(float(z),5) for z in FG2T@a['ax']],c=[round(float(z),4) for z in FG2T@a['c']+sh])
            if a.get('i'):b['i']=a['i']
            if a.get('mn') is not None:b['mn']=a['mn'];b['mx']=a['mx']
            A.append(b)
        key=json.dumps([A,p['gearpart']])
        if key not in chains:chains[key]=len(cl);cl.append(dict(a=A,g=int(p['gearpart'])))
        ci=chains[key];met='m' if re.search(r'chrome|^rim$|Intake|engnose$|^ible|^oble|^slat\d$|flap[12]$|leading|tailpipe|Exhaust|ozzle|apuexht|engcore|Spinner',nm) else 'd' if re.search(r'[Tt]ire|Wheel(?!.*[Ss]trut)|FanBack|cascade|^lhww|^rhww|ngww|gearbay',nm) else 'p'
        if re.search('Windsheild',nm):met='w'
        fl=p['file'].lower();ec=0
        if (re.search('cfm56|ge_cf6|trent',fl) and not re.search('pylon|fairing',nm.lower())) or (k=='b738' and re.search(r'^(duct|eng(core|nose)|fan$|fan_|.*reverser|tailpipe)',nm)):cx=float((P[:,1].min()+P[:,1].max())/2);ec=round(min(dict(a320=[5.63],b738=[4.9],b744=[13.46,21.23],a388=[14.9,25.7])[k],key=lambda e:abs(e-abs(cx)))*(1 if cx>0 else -1),2)
        met=p.get('met') or met;ec=p.get('ec',ec);glass=bool(re.search(r'windows|windscreen|^glas|leftwindow|rightwindow|navglass|panel_1_glass|[Gg]lass',nm)) or (C[:,3].mean()<.7)
        if re.search(r'^fan$|^fan_1|Blades|fan\.\d|FanL|FanSpin',nm):met='f'
        if k=='b738' and nm=='engnose':t=None;C[:,:3]=(.86,.87,.89)
        sc_=p.get('scr')
        if sc_:
            T=np.zeros((len(P),2))
            for sd in((P[:,1]<0),(P[:,1]>=0)) if P[:,1].max()-P[:,1].min()>.5 else (np.ones(len(P),bool),):
                if sd.any():Q=P[sd];lo,hi=Q.min(0),Q.max(0);T[sd]=np.column_stack([(Q[:,1]-lo[1])/(hi[1]-lo[1]),(Q[:,2]-lo[2])/(hi[2]-lo[2])])
            t=None;met='S'+sc_;glass=False;D[:]=True
        for d in(False,True):
            m=np.repeat(D,3)==d
            if not m.any():continue
            G.setdefault((ci,t if not glass else (t if t and 'glass' in t else None),met,d,glass,ec,p.get('var',0)),[]).append((P[m]@FG2T.T+sh,N[m]@FG2T.T,T[m],np.column_stack([C[m][:,:3] if (not t or glass) else np.ones((m.sum(),3)),C[m][:,3:]])))
    allP=np.concatenate([g[0] for v in G.values() for g in v]);allN=np.concatenate([g[1] for v in G.values() for g in v]);off=np.cumsum([0]+[sum(len(g[0]) for g in v) for v in G.values()]);UQ,iv=np.unique(np.round(np.hstack([allP,allN]),3),axis=0,return_inverse=True);AO=bake_ao(UQ[:,:3],UQ[:,3:],np.arange(len(allP)).reshape(-1,3) if 0 else iv.reshape(-1,3),rad or (.6 if k=='c172' else 3.2))[iv.reshape(-1)];print('  AO',AO.min().round(2),AO.mean().round(2));sc=float(np.abs(allP).max()/32767);buf=bytearray();ms=[];tv=tt=0
    for gi,((ci,t,met,d,gl,ec,var),v) in enumerate(G.items()):
        P,N,T,C=[np.concatenate([g[i] for g in v]) for i in range(4)];C[:,3]=AO[off[gi]:off[gi+1]];u0=T.min(0);us=np.maximum(T.max(0)-u0,1e-6)
        q=np.zeros((len(P),1),dtype=[('p','<i2',4),('n','i1',4),('c','u1',4),('t','<u2',2)]).reshape(-1);q['p'][:,:3]=np.round(P/sc);q['n'][:,:3]=np.round(N*127);q['c']=np.round(np.clip(C,0,1)*255);q['t']=np.round((T-u0)/us*65535)
        U,inv=np.unique(q,return_inverse=True);inv=inv.reshape(-1);
        # Reihenfolge nach erstem Auftreten, gut für den Vertex-Cache
        first=np.full(len(U),1<<31);np.minimum.at(first,inv,np.arange(len(inv)));o=np.argsort(first);r=np.empty_like(o);r[o]=np.arange(len(o));U=U[o];I=r[inv].astype('<u4' if len(U)>65535 else '<u2')
        while len(buf)%4:buf+=b'\0'
        ms.append(dict(n=ci,t=t,m=met,d=int(d),g=int(gl),e=ec,**({'w':var} if var else {}),v=len(U),i=len(I),o=len(buf),u=[round(float(z),6) for z in(*u0,*us)]));buf+=U.tobytes()
        while len(buf)%4:buf+=b'\0'
        ms[-1]['io']=len(buf);buf+=I.tobytes();tv+=len(U);tt+=len(I)//3
    tp=allP[np.argmax(allP[:,0])];mid=allP[np.abs(allP[:,0])<.8];b=mid[np.abs(mid[:,2])<4] if not pit else allP;ex=dict(tip=tp.round(2).tolist(),top=round(float(b[:,1].max()),2),bot=round(float(b[:,1].min()),2),z=[round(float(allP[:,2].min()),2),round(float(allP[:,2].max()),2)],sh=sh.round(3).tolist())
    h=json.dumps(dict(ex=ex,s=sc,nodes=cl,mesh=ms,cs=cs),separators=(',',':')).encode();h+=b' '*(-len(h)%4);open(OUT+f'air/{out}.bin','wb').write(struct.pack('<I',len(h))+h+buf)
    print(k,ex,'Vertices',tv,'Dreiecke',tt,'Meshes',len(ms),'Knoten',len(cl),'KB',(len(buf)+len(h))//1024,[ (t,os.path.getsize(OUT+'air/'+t)//1024) for t in TX.values() if t])
if __name__=="__main__":
    for k in sys.argv[1:]:main(k)
