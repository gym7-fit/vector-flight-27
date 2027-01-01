# 737 MAX 8 aus dem freien FlightGear-Projekt 737-MAX (GPL 2, REXO-77/737-MAX).
# Die dortige 737-8 hat Rumpflänge der MAX 9 (42,2 m): Rumpf vor dem Flügel um 1,57 m, dahinter um 1,07 m gekürzt -> 39,5 m.
import sys,re,math,copy,numpy as np,xml.etree.ElementTree as E
import build as B,export as X
R=B.H+'max/REXO-77_737-MAX/'
def prep():
    a=E.parse(R+'Models/737-9.xml');r=a.getroot();r.find('path').text='737-8.ac';c=E.parse(R+'Models/animation-common.xml').getroot()
    i=[j for j,e in enumerate(r) if e.get('include')=='animation-common.xml'][0];r.remove(r[i])
    for j,e in enumerate(c):r.insert(i+j,e)
    for e in list(r):
        if e.tag=='model':r.remove(e)
    a.write(R+'Models/x8.xml')
B.CF['b38m']=dict(xml='max/REXO-77_737-MAX/Models/x8.xml',root='max/REXO-77_737-MAX',ex=r'^interior|^door\...I|^hinge\...I|^cdoor\....I|^cargo\.|^overlay|^whiskers|^Plane$',main_tex='737-8.png',size=4096)
osig=B.sig;B.sig=lambda k,p,n,x:osig('b738' if k=='b38m' else k,p,n,x)
fx=lambda x:np.interp(x,[-10.2,-5.2,5.2,9.05],[1.57,0,0,-1.07])
def comps(p):
    n=len(p['v']);u=list(range(n))
    def f(a):
        while u[a]!=a:u[a]=u[u[a]];a=u[a]
        return a
    for _,_,r in p['s']:
        for q in r[1:]:u[f(q[0])]=f(r[0][0])
    return np.array([f(i) for i in range(n)])
def load():
    prep();ps=B.build('b38m');K=[p for p in ps]
    for p in ps:
        v=p['v']=p['v'].copy();n=p['name'];ox=v[:,0].copy()
        if n in('fuselage','belly'):v[:,0]+=fx(v[:,0])
        elif re.search(r'antenn|sensor|beacon|static-port|strobeA',n):
            c=comps(p)
            for i in set(c):q=c==i;v[q,0]+=fx(v[q,0].mean())
        elif not re.match(r'wing|flap|slat|cover|aileron|spoiler|mlg|n[12]\.|light\.strobe[LR]|lightning\.wing|lights',n):
            d=float(fx(v[:,0].mean()));v[:,0]+=d
            for a in p['A']:a['c']=np.array(a['c'],float)+[d,0,0]
        p['file']='max.ac'
        for a in p['A']:
            if a.get('i'):a['i']=sorted([list(z) for z in a['i']])
        if n in('mlg.scissorLL','mlg.scissorLR'):# beide Teile enthalten beide Seiten: je Bein nur die eigene behalten
            sd=-1 if n.endswith('LL') else 1;p['s']=[f for f in p['s'] if np.mean([p['v'][q[0]][1] for q in f[2]])*sd>0]
    return ps
if __name__=='__main__':
    ps=load();al=np.vstack([p['v'] for p in ps]);print(al.min(0).round(2),al.max(0).round(2))
    for p in ps:
        if p['A']:print(p['name'],[(a['s'],a['t'],round(a['k'],2),round(a['f'],2),bool(a.get('i'))) for a in p['A']])
X.POSE['b38m']=(1.99,-2.87,3.35,1.35);X.CS['b38m']=.72;X.LIV['b38m']=None
SH=np.array([0,-.48,-.64])   # Modell (rechts,oben,hinten) -> Simulator
WHITE=(.965,.97,.975);GREY=(.70,.725,.745)
def style(ps):
    o=[];fan=[]
    for p in ps:
        n=p['name'];p['crease']=p['crease'] if p['crease'] and p['crease']<80 else 45
        def solid(c,tex=None):
            p['tex']=tex;p['mats']=[dict(m,rgb=list(c),trans=[0.]) for m in p['mats']]
        if re.match(r'(mlg|nlg)\.(?!cover|door|bay|tire|axle)',n):p['gearpart']=True
        else:p['gearpart']=False
        if n.startswith('spoiler'):
            for a in p['A']:
                if a['f']==1:a['f']=38.
        for a in p['A']:
            if a['s']=='fan':a['f']=1. if a['f']>0 else -1.
        if 'tire' in n:# Rollen um die eigene Achse, vor allen anderen Bewegungen
            v=p['v'];p['A']=p['A']+[dict(mn=None,mx=None,t='spin',s='roll',k=1,f=-1.,o=0.,ax=np.array([0,1,0.]),c=(v.min(0)+v.max(0))/2)];p['met']='d'
        if n[:3] in('n1.','n2.'):p['ec']=5.14*(1 if p['v'].mean(0)[1]>0 else -1)
        if re.match(r'wing\.[UB]|flap|slat\.box|aileron|spoiler|cover\.|mlg\.cover[LR][12]$',n):solid(GREY)
        elif re.match(r'elevator|h-stab',n):solid((.80,.815,.83))
        elif re.search('chrome|opening',n) or re.match(r'slat\.[LR]',n):solid((.80,.815,.83));p['met']='m'
        elif re.search(r'pylon',n):solid(WHITE)
        elif n in('n1.exhaust','n2.exhaust'):p['met']='m'
        elif n in('n1.fan','n2.fan'):p['met']='f'
        elif re.search(r'\.bay|apu\.intake|^apu$',n):solid((.16,.165,.17));p['met']='d'
        elif 'strobe' in n:solid((.9,.9,.9))
        elif n=='windshield':p['name']='windscreen';solid((.03,.035,.04))
        elif n=='winglet.L' or n=='winglet.R':pass
        o.append(p)
    return o
if __name__=='__main__' and 'atlas' in sys.argv:
    from PIL import Image,ImageDraw
    ps=load();D=Image.new('RGB',(1600,1600),'white');d=ImageDraw.Draw(D);C={}
    for p in ps:
        if p['tex'] and '737-8.png' in p['tex']:
            g=p['name'].split('.')[0][:5];c=C.setdefault(g,tuple(int(z) for z in np.random.RandomState(len(C)+3).randint(0,200,3)))
            for _,_,r in p['s']:d.polygon([(q[1]*1600,1600-q[2]*1600) for q in r],outline=c)
            u=np.array([q[1:] for s in p['s'] for q in s[2]]);d.text((u[:,0].mean()*1600,1600-u[:,1].mean()*1600),p['name'],fill=(255,0,0))
    D.save('/tmp/atlas.png')
def paint(ps):
    """Haupttextur und Relief (Fenster, Türen, Blechstöße) nach Raumlage zeichnen"""
    from PIL import Image
    from scipy import ndimage as ndi
    W=4096;P=X.posmap(ps,'737-8.png',W,W);x,y,z=[np.nan_to_num(P[...,i],nan=-99) for i in range(3)];ay=np.abs(y)
    C=np.ones((W,W,3),np.float32)*np.array([241,243,244.]);win=np.zeros((W,W),np.float32);rel=np.zeros((W,W),np.float32)
    cf=Image.open(R+'Models/CFM-LEAP.png').convert('RGB').crop((0,0,4096,2048)).resize((W//2,W//4),Image.LANCZOS);cf=np.array(cf).astype(np.float32);j0=int(.525*W);blk=cf[:int(.245*W)];q=blk.mean(2)>250;blk[q]=(241,243,244);C[j0:j0+len(blk),:W//2]=blk
    eng=np.zeros((W,W),bool);eng[j0:j0+len(blk),:W//2]=1
    fus=(x>-90)&(ay<2.2)&(z<2.6)&(x<21.2)&~eng
    def box(cx,cz,hx,hz,r):a=np.abs(x-cx)-hx+r;b=np.abs(z-cz)-hz+r;return np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-r
    px=1/87.
    old=[p for p in B.build('b738') if p['name']=='rearwindows.ext'][0];c=comps(old);S=set()
    for i in set(c):
        m=old['v'][c==i];S.add((round(float((m[:,0].min()+m[:,0].max())/2)+1.7,2),round(float((m[:,2].min()+m[:,2].max())/2)-.12,3),bool(m[:,1].mean()>0)))
    print('Fenster',len(S),sorted(S)[:3],sorted(S)[-2:])
    for cx,cz,r in S:
        s=fus&(ay>1.2)&((y>0)==r)&(np.abs(x-cx)<.3)&(np.abs(z-cz)<.35);j,i=np.where(s)
        if not len(j):continue
        sl=np.s_[j.min():j.max()+1,i.min():i.max()+1];a=np.abs(x[sl]-cx)-.125+.095;b=np.abs(z[sl]-cz)-.18+.095;d=np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-.095;k=s[sl]
        win[sl]=np.where(k,np.maximum(win[sl],np.clip(.5-d/px,0,1)),win[sl]);e=np.exp(-((d-.022)/.012)**2)*k;C[sl]*=(1-.13*e)[...,None];rel[sl]-=e*.5
    L=np.zeros((W,W),np.float32);ln=lambda d,w=.007:np.clip(1.15-np.abs(d)/(w+px*.55),0,1)
    side=fus&(ay>.9)
    for cx in(-1.26,-.52):d=box(cx,.80,.255,.47,.09);L=np.maximum(L,ln(d)*side)
    top=fus&(ay<1.95)
    for cx in(-16.2,-14.6,-12.4,-9.1,-5.9,-2.9,.4,3.6,7.0,10.1,12.2,14.7,16.6,18.9):L=np.maximum(L,ln(x-cx,.004)*top*.55)
    for cz in(2.05,.28,-.42):L=np.maximum(L,ln(z-cz,.004)*(fus&(x>-14.5)&(x<14)&(ay>.6))*.4)
    C*=(1-.42*L)[...,None];rel-=L*.8
    # Cockpitscheiben: große Dreiecke der Scheibengruppe
    w=[p for p in ps if p['name']=='windshield'][0];g=np.zeros((W,W),np.uint8);import cv2
    for _,_,r in w['s']:
        t=np.array([[q[1]*W,(1-q[2])*W] for q in r]);e=np.linalg.norm(t-np.roll(t,1,0),axis=1);a=abs(cv2.contourArea(t.astype(np.float32)))
        if a/max(e.max(),1)>32:cv2.fillPoly(g,[np.round(t).astype(np.int32)],255)
    g=cv2.erode(g,np.ones((9,9),np.uint8));win=np.maximum(win,cv2.GaussianBlur(g,(0,0),1.2)/255.)
    fr=np.zeros((W,W),np.uint8)
    for _,_,r in w['s']:cv2.fillPoly(fr,[np.round([[q[1]*W,(1-q[2])*W] for q in r]).astype(np.int32)],255)
    q=(fr>0)&(g==0);C[q]=(96,100,104)
    # Flecken und leichte Alterung
    rs=np.random.RandomState(4);n=ndi.gaussian_filter(rs.rand(256,256),2.2);n=(n-n.mean())/n.std();n=cv2.resize(n.astype(np.float32),(W,W),interpolation=cv2.INTER_CUBIC);C*=(1+.006*n)[...,None];C*=(1-.05*np.clip((-.9-z)/.7,0,1)*fus)[...,None]
    hole=np.isnan(P[...,0]);i=ndi.distance_transform_edt(hole,return_distances=False,return_indices=True);C=C[i[0],i[1]];win=win[i[0],i[1]]*1.;rel=rel[i[0],i[1]]
    Image.fromarray(C.clip(0,255).astype(np.uint8)).save(B.OUT+'air/b38m_737800.webp',quality=90,method=5)
    Image.fromarray(np.dstack([win*255,128+rel*46,np.zeros((W,W))]).clip(0,255).astype(np.uint8)).save(B.OUT+'air/b38m_det.webp',quality=88,method=5)
def ext():
    import os
    ps=load()
    for p in ps:# Gondelhauben in die Haupttextur übernehmen, damit die Lackierung sie erfasst
        if re.match(r'n[12]\.(cowl|reverser|panel)$',p['name']):
            u=np.array([q[1:] for s in p['s'] for q in s[2]]);print(p['name'],u.min(0),u.max(0))
            if p['name'][3:]!='panel':
                p['tex']='737-8.png';p['s']=[(f,m,[(i,a*.5,1-(.525+min(1-b,.49)*.5)) for i,a,b in r]) for f,m,r in p['s']]
    ps=[p for p in ps];keep=[p for p in ps if p['tex'] and '737-8.png' in p['tex'] and not re.match(r'wing\.|spoiler|cover\.',p['name'])]
    paint(keep);ot=X.tex;X.tex=lambda k,q,t,d:'b38m_737800.webp' if os.path.basename(t)=='737-8.png' else ot(k,q,t,d)
    ps=style(ps)
    for p in ps:
        if p['name']=='windscreen':
            p['name']='windshield';p['tex']='737-8.png';p['mats']=[dict(m,rgb=[1,1,1]) for m in p['mats']]
    from max8 import part,loft,ring
    w=[p for p in ps if p['name']=='windshield'][0];v=np.round(w['v'],3);U,I=np.unique(v,axis=0,return_inverse=True);I=I.reshape(-1);ed={}
    for _,_,r in w['s']:
        for a,b in zip(r,r[1:]+r[:1]):
            a,b=I[a[0]],I[b[0]]
            if a!=b:ed.setdefault((min(a,b),max(a,b)),[]).append((a,b))
    nx={}
    for l in ed.values():
        if len(l)==1:nx.setdefault(l[0][0],[]).append(l[0][1]);nx.setdefault(l[0][1],[]).append(l[0][0])
    L=[];seen=set()
    for s0 in nx:
        if s0 in seen:continue
        q=[s0];seen.add(s0)
        while 1:
            c=[n for n in nx[q[-1]] if n not in seen]
            if not c:break
            q.append(c[0]);seen.add(c[0])
        L.append(q)
    f=lambda q:float(np.linalg.norm(sum(np.cross(U[q[i]]-U[q[0]],U[q[i+1]]-U[q[0]]) for i in range(1,len(q)-1)))/2) if len(q)>2 else 0
    L=sorted(L,key=f);print('Scheiben',[(len(q),round(f(q),2),U[q].mean(0).round(2).tolist()) for q in L])
    for i,q in enumerate(L):
        if .08<f(q)<.9:ps.append(dict(part(f'windscreen{i}',U[q],[list(range(len(q)))],(.03,.035,.04),two=1),met='p'))
    for sd in(-1,1):
        fan=[p for p in ps if p['name']==('n1.fan' if sd<0 else 'n2.fan')][0]['v'];c=(fan.min(0)+fan.max(0))/2;v,F=loft([ring(-3.9,r,c[1],c[2],48,flat=1) for r in(.93,.3)])
        ps.append(dict(part('fanback',v,F,(.05,.055,.06),two=1),met='d',ec=5.14*sd))
    for p in ps:
        if re.match(r'n[12]\.(exhaust|reverser|interior|panel|cowl)',p['name']):p['s']=[(f|32,m,r) for f,m,r in p['s']]
    # Einlauflippe: weich verrundet, Normalen über die Naht zu Haube und Einlaufkanal gemittelt
    D={p['name']:p for p in ps}
    for e in('n1.','n2.'):
        def fn(p):
            o={}
            for f,_,r in p['s']:
                q=p['v'][[a[0] for a in r]];n=sum(np.cross(q[i],q[(i+1)%len(q)]) for i in range(len(q)))
                for a in r:k=tuple(np.round(p['v'][a[0]],3));o[k]=o.get(k,0)+n
            return o
        # Lippe neu: runder Nasenquerschnitt (Ellipsenbogen) zwischen Haubennaht und Einlaufkanal
        L=D[e+'opening'];w=L['v'];xo=w[:,0].max();K=np.round(w,3);C0=D[e+'cowl']['v'];cy=(C0[:,1].min()+C0[:,1].max())/2;cz=(D[e+'interior']['v'][:,2].min()+D[e+'interior']['v'][:,2].max())/2
        ks=lambda p:{tuple(z) for z in np.round(p['v'],3)}
        O=np.array(sorted({tuple(z) for z in K}&ks(D[e+'cowl'])));I=np.array(sorted({tuple(z) for z in K}&ks(D[e+'interior'])))
        # Kontur nach dem Vorbild: ab x=-3 stetig nach innen gekrümmt, Öffnung enger
        from scipy.interpolate import PchipInterpolator as PC
        kx=lambda x:np.where(x<-3.6,-3.6+(x+3.6)*.85,x);g_=lambda s_:(1-(1-s_)**2)**.5;qa=PC([-5.3,-4.715,-4.45,-4.25,-3.9,-3.55,-3],[.918,.918,.928,.941,.971,.99,1]);qi=PC([-5.3,-5.09,-4.6,-4.3,-3],[.89,.9,.965,.993,1])
        def form(P,q):
            P=np.round(np.asarray(P,float),3);k=q(np.clip(P[:,0],-5.3,-3));k=np.where(P[:,0]>-3.05,1,k);o=P.copy();o[:,0]=kx(P[:,0]);o[:,1]=cy+(P[:,1]-cy)*k;o[:,2]=cz+(P[:,2]-cz)*k;return np.round(o,3)
        O,I=form(O,qa),form(I,qi);print([p['name'] for p in ps if p['name'].startswith(e)])
        for p in ps:
            if not p['name'].startswith(e) or p is L:continue
            v=p['v']
            if p['name']==e+'interior':p['v']=form(v,qi)
            elif v[:,0].min()<-3.55 and np.hypot(v[:,1]-cy,v[:,2]-cz).max()>1.05 and 'fan' not in p['name']:p['v']=form(v,qa)
        O_ring,I_ring=O.copy(),I.copy()
        def ringf(Q):
            an=np.arctan2(Q[:,2]-cz,Q[:,1]-cy);o=np.argsort(an);an=an[o];q=Q[o];from scipy.interpolate import CubicSpline as CS
            _,iu=np.unique(np.round(an,2),return_index=True);an=an[iu];q=q[iu];r=np.hypot(q[:,1]-cy,q[:,2]-cz);cs=CS(np.r_[an,an[0]+2*np.pi],np.c_[np.r_[r,r[0]],np.r_[q[:,0],q[0,0]]],bc_type='periodic')
            def from_(t):
                z=cs((t-an[0])%(2*np.pi)+an[0]);return np.array([z[1],cy+z[0]*np.cos(t),cz+z[0]*np.sin(t)])
            return from_
        fo,fi=ringf(O),ringf(I);N=96;tt=np.linspace(-np.pi,np.pi,N,endpoint=False);rows=[]
        prof=[('o',u) for u in np.linspace(0,1,13)]+[('i',u) for u in np.linspace(1,0,10)[1:]]
        xn=float(kx(w[:,0].min()))
        for typ,u in prof:
            r=[]
            for t in tt:
                a_,b_=fo(t),fi(t);nz=a_*.24+b_*.76;nz[0]=xn+(a_[0]-O[:,0].mean())*.5;q0=a_ if typ=='o' else b_
                ph=u*np.pi/2;p=np.empty(3);p[0]=q0[0]+(nz[0]-q0[0])*np.sin(ph)**.92;p[1:]=nz[1:]+(q0[1:]-nz[1:])*np.cos(ph)**.92
                if typ=='o':w_=1-u;p[0]=nz[0]+(a_[0]-nz[0])*w_*w_;p[1:]=nz[1:]+(a_[1:]-nz[1:])*g_(.21*w_*w_)/g_(.21)  # Verjüngung wie beim Vorbild, runde Nase
                else:p[0]=q0[0]+(nz[0]-q0[0])*np.sin(ph);p[1:]=nz[1:]+(q0[1:]-nz[1:])*np.cos(ph)
                r.append(p)
            rows.append(r)
        from max8 import loft as lf
        v,F=lf(rows);v=np.array(v);c=np.array([v[:,0].mean(),cy,cz]);n0=np.cross(v[F[0][1]]-v[F[0][0]],v[F[0][2]]-v[F[0][0]]);out=n0@np.r_[0,v[F[0][0]][1:]-c[1:]]>0;F=F if out else [f[::-1] for f in F]
        # Nahtpunkte der alten Ringe exakt treffen, damit keine Ritze bleibt
        L['v']=v;L['s']=[(16,0,[(i,0,0) for i in f]) for f in F];L['mats']=L['mats'][:1]
        for o in('cowl','interior'):
            Z=D[e+o]['v'];R_=O if o=='cowl' else I;f_=fo if o=='cowl' else fi
        A=fn(L);L['crease']=85;L['rund']=dict(tol=.004,mx=1);print('Lippe',xn,xo,len(O),len(I),out)
        for o in('cowl','interior'):
            Op=D[e+o];b=fn(Op);Rg=O_ring if o=='cowl' else I_ring;rw=np.array(rows[0] if o=='cowl' else rows[-1]);u_=lambda z:z/np.linalg.norm(z)
            lk=[tuple(np.round(z,3)) for z in rw];ln=np.array([u_(A[z]) for z in lk]);la=np.arctan2(rw[:,2]-cz,rw[:,1]-cy);ck=[tuple(z) for z in Rg if tuple(z) in b];cn=np.array([u_(b[z]) for z in ck]);ca=np.array([np.arctan2(z[2]-cz,z[1]-cy) for z in ck]);oo=np.argsort(ca);ca,cn=ca[oo],cn[oo];ck=[ck[i] for i in oo]
            ip=lambda t,x,y:u_(np.array([np.interp(t,np.r_[x-2*np.pi,x,x+2*np.pi],np.tile(y[:,c],3)) for c in range(3)]));lo_=np.argsort(la)
            fL={k:u_(n+ip(t,ca,cn)) for k,n,t in zip(lk,ln,la)};fC={k:u_(n+ip(t,la[lo_],ln[lo_])) for k,n,t in zip(ck,cn,ca)};print(e+o,'Naht',len(fL),len(fC))
            L.setdefault('nfix',{}).update(fL);Op.setdefault('nfix',{}).update(fC);O=Op
            O['rund']=dict(tol=.0009,mx=4,bd=-4.3);O['crease']=max(O['crease'] or 0,40)
    X.main('b38m',ps,'b38m')
if __name__=='__main__' and 'ext' in sys.argv:ext()
