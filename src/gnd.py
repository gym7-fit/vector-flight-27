# Rollwege, Vorfelder, Markierungen, Lichter und Schilder aus apt.dat (X-Plane/FlightGear, GPL)
import json,math,struct,re,sys,os,numpy as np,cv2
import mapbox_earcut as ec,shapely
from shapely.geometry import Polygon,MultiPolygon,LineString,Point,box
from shapely.ops import unary_union,nearest_points
sys.path.insert(0,'/home/claude/conv');from stg import APD
OUT=os.environ.get('GND','/home/claude/raw/gnd/');os.makedirs(OUT,exist_ok=True);A=json.load(open('/home/claude/raw/apt_sel.json'))
SF=['KSFO','','','','28R',[['10L','28R',37.628742,-122.39341,37.613538,-122.35716,61,0,91,1.5,4,0],['10R','28L',37.626298,-122.393124,37.61172,-122.358367,61,0,91,1.8,4,0],['01L','19R',37.607898,-122.38295,37.626476,-122.37063,61,197,0,3,2.7,0],['01R','19L',37.606333,-122.381061,37.627346,-122.367124,61,171,0,3.7,3,0]]]
WID={1:.3,2:.3,3:.45,4:2.1,5:.9,6:2.1,7:1.5,8:.45,9:.9,20:.3,21:1.0,22:.3}
# Eine lückenlose Fläche je Platz: Beton, Asphalt (ohne Überlappung), dazu das Flugbetriebsgebiet (Art 3) als Maske für das Luftbild
def polys(g):return [p for p in(getattr(g,'geoms',[g]) if g is not None else []) for p in(getattr(p,'geoms',[p])) if p.geom_type=='Polygon' and p.area>.5]
def ring(rs):
    g=None
    for r in rs:
        q=shapely.make_valid(Polygon(r));q=unary_union(polys(q)) if polys(q) else None
        if q is not None:g=q if g is None else g.symmetric_difference(q)
    return g
def flaeche(k,PO,CL,RW,xy0):
    con=Polygon();asp=Polygon()
    for s,rs in PO:
        g=ring(rs)
        if g is None:continue
        if s==2 or s>=50:con=con.union(g);asp=asp.difference(g)
        elif s in(1,11) or 20<=s<50:asp=asp.union(g);con=con.difference(g)
        elif s in(3,4,5):con=con.difference(g);asp=asp.difference(g)
    pad=con.union(asp);b0=lambda g,r,j='round':g.buffer(r,join_style=j)
    rw=unary_union([LineString([u,v]).buffer(w,cap_style='flat') for u,v,w in RW])
    # Gebäudegrundrisse aus dem Modellpaket: Spalte zwischen Vorfeld und Gebäude schließen
    bld=Polygon();f=AIRP%k
    if os.path.exists(f):
        r=open(f,'rb').read();n=struct.unpack('<I',r[:4])[0];h=json.loads(r[4:4+n]);o,N,c=h['mask'];M=np.unpackbits(np.frombuffer(r,np.uint8,N*N//8,4+n+o),bitorder='little').reshape(N,N)
        cs,_=cv2.findContours(M,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);L=[]
        for q in cs:
            if len(q)>2 and cv2.contourArea(q)>12:L.append(shapely.make_valid(Polygon(q.reshape(-1,2)*float(c)-4400+2)))
        bld=unary_union(L).buffer(-2) if L else bld
    near=b0(pad,60)
    nb=unary_union([p for p in polys(bld) if p.distance(pad)<45]) if polys(bld) else Polygon()
    U=pad.union(nb);fill=b0(b0(U,24),-24).difference(U).intersection(near)
    fill=unary_union([p for p in polys(fill) if p.distance(pad)<1 and (p.distance(nb)<1 if not nb.is_empty else False)]);con=con.union(fill).union(nb.intersection(b0(pad,30)))
    # Anschluss an die Bahnen: schmale Lücken schließen, Ausrundungen bleiben
    pad=con.union(asp);rb=b0(rw,0);J=b0(b0(pad.union(rb),12),-12).difference(pad.union(rb));J=unary_union([p for p in polys(J) if p.distance(rb)<1 and p.distance(pad)<1])
    # jede Rollleitlinie liegt auf einem Weg mit mindestens 23 m Breite (kleine Platzwege schmaler lassen)
    ln=unary_union([LineString(c) for c in CL]) if CL else Polygon();lo=b0(ln.difference(b0(pad,1)),9)
    for l in CL:
        g=LineString(l)
        if g.length<30:continue
        m=np.median([Point(g.interpolate(t,normalized=True)).distance(pad.boundary) if pad.contains(g.interpolate(t,normalized=True)) else 0 for t in np.linspace(.05,.95,15)])
        if 7.5<m<11:lo=lo.union(g.buffer(11.5,cap_style='flat'))
    # Stände außerhalb der Fläche bekommen Boden
    st=[]
    for s in STA.get(k,[]):
        p=Point(xy0(s[1],s[2]));d=p.distance(pad);r=min(s[4]+6,45)
        if d<700 and b0(p,r).difference(pad).area>.2*math.pi*r*r:st.append(b0(p,r))
    if st:
        sd=unary_union(st);sd=b0(b0(sd.union(pad.intersection(b0(sd,120))),45),-45).intersection(b0(sd,70)).difference(rw.buffer(40));st=[sd]
        for q in polys(sd):
            if q.distance(pad)>.5:a_,b_=nearest_points(q,pad);m_=np.array(q.centroid.coords[0]);st.append(LineString([m_,a_,b_]).buffer(14))
    if st:   # durch Stände und Gebäude eingeschlossene Restinseln füllen, echte Grasinseln bleiben
        alt=[Polygon(i) for p in polys(pad) for i in p.interiors]
        for p in polys(unary_union([pad,nb,*st])):
            for i in p.interiors:
                q=Polygon(i)
                if q.area<4e4 and q.distance(st[0])<1 and not any(a_.intersection(q).area>.7*q.area for a_ in alt):st.append(q.buffer(.5))
    add=unary_union([J,lo,*st]);add=add.difference(pad)
    for p in polys(add):
        if p.distance(con)<=p.distance(asp) and p.intersection(b0(con,1)).area>=p.intersection(b0(asp,1)).area:con=con.union(p)
        else:asp=asp.union(p)
    asp=asp.difference(con);al=con.union(asp);al=b0(b0(al,1.2),-1.2)   # Haarrisse zwischen Teilflächen
    asp=asp.union(al.difference(con.union(asp)).difference(b0(con,.6)));con=al.difference(asp)
    inner=unary_union([LineString([u+(v-u)/np.linalg.norm(v-u)*3,v-(v-u)/np.linalg.norm(v-u)*3]).buffer(w-3,cap_style='flat') for u,v,w in RW])
    S=lambda g:g.difference(inner).simplify(.12)
    # Flugbetriebsgebiet: Bahnen und Rollwege mit Umgebung, Zwischenräume geschlossen; die Landseite hinter Gebäuden bleibt Luftbild
    eng=al.difference(b0(b0(al,-24),26));V=rw.buffer(95).union(eng.buffer(70)).union(al.buffer(25));V=b0(b0(V,110),-110).difference(b0(nb,3) if not nb.is_empty else Polygon())
    if not nb.is_empty:V=V.difference(b0(nb,60).difference(b0(al,8)).difference(b0(eng.union(rw),60)))
    V=unary_union([Polygon(p.exterior,[i for i in p.interiors if Polygon(i).area>4e5 or Polygon(i).intersects(nb)]) for p in polys(V)]).simplify(3);o=[]
    # Plattenraster folgt der Richtung des nächsten geraden Rollwegstücks, Vorfelder der Hauptbahn
    sg=[]
    for l in CL:
        d=np.diff(l,axis=0);n=np.hypot(*d.T);i=0
        while i<len(d):
            j=i;ang=math.atan2(d[i][1],d[i][0])
            while j+1<len(d) and abs((math.atan2(d[j+1][1],d[j+1][0])-ang+math.pi)%(2*math.pi)-math.pi)<.03:j+=1
            if np.linalg.norm(l[j+1]-l[i])>35:sg.append((LineString([l[i],l[j+1]]),ang))
            i=j+1
    u,v,_=RW[0];a0=math.atan2(*(v-u)[::-1]);wide=b0(b0(al,-26),27);T=shapely.STRtree([s for s,_ in sg]) if sg else None
    def emit(g,c,ori=1):
        for p in polys(g):
            p=shapely.orient_polygons(p) if hasattr(shapely,'orient_polygons') else p
            rs=[np.array(r.coords)[:-1] for r in(p.exterior,*p.interiors)];rs=[r for r in rs if len(r)>2]
            V_=np.concatenate(rs);I=ec.triangulate_float64(V_,np.cumsum([len(r) for r in rs]).astype(np.uint32)).reshape(-1,3);T_=[V_[i] for i in I]
            pw=shapely.prepared.prep(wide)
            while T_:
                q=T_.pop();e=[np.linalg.norm(q[1]-q[0]),np.linalg.norm(q[2]-q[1]),np.linalg.norm(q[0]-q[2])];j=int(np.argmax(e))
                if e[j]>(90 if c<3 else 400):m=(q[j]+q[(j+1)%3])/2;T_+=[np.array([q[j],m,q[(j+2)%3]]),np.array([m,q[(j+1)%3],q[(j+2)%3]])];continue
                if (q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[1][1]-q[0][1])*(q[2][0]-q[0][0])>0:q=q[::-1]
                an=a0;m=Point(q.mean(0))
                if T is not None and ori and not pw.contains(m):
                    i=int(T.nearest(m))
                    if sg[i][0].distance(m)<60:an=sg[i][1]
                w=c+4*(round(math.degrees(an))%90)
                for x in q:o.append((round(x[0],2),round(x[1],2),w))
    emit(S(con),2);emit(S(asp),1);n=len(o)//3;emit(V,3,0);print('  Fläche Beton %.0f Asphalt %.0f Gebiet %.0f Tsd. m², Füllung %.0f, Dreiecke %d + %d'%(con.area/1e3,asp.area/1e3,V.area/1e3,(fill.area+add.area)/1e3,n,len(o)//3-n));return o,al,inner
FIT={};AIRP='/home/claude/raw/airp/ap_%s.raw';STA=json.load(open('/home/claude/raw/navp/nav.json'))['st']
def conv(a):
    k=a[0];r=a[5][0];b0=(r[2]+r[4])/2;l0=(r[3]+r[5])/2;s0=math.sin(math.radians(b0));RN=6378137/math.sqrt(1-.00669438*s0*s0);RM=6378137*(1-.00669438)/(1-.00669438*s0*s0)**1.5
    xy=lambda b,l:np.array([math.radians(l-l0)*RN*math.cos(math.radians(b0)),-math.radians(b-b0)*RM])
    RW=[(xy(q[2],q[3]),xy(q[4],q[5]),q[6]/2) for q in a[5]]
    # apt.dat liegt je nach Platz verschoben (Hannover 26 m): starre Lage (Drehung, Verschiebung) aus den Bahnenden gegen die echten Bahnlagen bestimmen
    FR=np.eye(2);FT=np.zeros(2);FC=np.zeros(2);xy0=xy;H=[]
    for l in A[k] if k!='KSFO' else ():
        t=l.split()
        if t[0]!='100':continue
        p=np.array([xy0(float(t[9]),float(t[10])),xy0(float(t[18]),float(t[19]))]);c=[]
        for u,v,w in RW:
            for q in(np.array([u,v]),np.array([v,u])):c.append((np.abs(p-q).sum(),q))
        e,q=min(c,key=lambda v:v[0])
        d=(q[1]-q[0])/np.linalg.norm(q[1]-q[0]);r0=p-q;la=np.abs(r0@np.array([-d[1],d[0]])).max();lo=np.abs(r0@d).max()
        if la<60 and lo<60:H.append((p,q,d))
    if H:
        # Längsabweichungen (versetzte Schwellen) nur schwach gewichten
        rows=[];rhs=[];FC=np.mean([h[1].mean(0) for h in H],0)
        for p,q,d in H:
            for s,t in zip(p,q):
                for n,w in((np.array([-d[1],d[0]]),1),(d,.35)):rows.append(w*np.array([n[0],n[1],n@np.array([-(s-FC)[1],(s-FC)[0]])]));rhs.append(w*n@(t-s))
        rows,rhs=np.array(rows),np.array(rhs);W=np.ones(len(rhs))
        for _ in range(12):g=np.linalg.lstsq(rows*W[:,None],rhs*W,rcond=None)[0];W=1/np.sqrt(1+((rows@g-rhs)/2)**2)   # robust: einzelne falsche Bahnenden zählen kaum
        g0=g
        if np.median(np.abs((rows*[1,1,0]@np.array([np.median([(t-s)[i] for p,q,_ in H for s,t in zip(p,q)]) for i in(0,1)]+[0])-rhs)[::2]))<6:   # Drehung nur, wenn die Verschiebung allein nicht reicht
            R2=rows[:,:2];W=np.ones(len(rhs))
            for _ in range(12):g=np.linalg.lstsq(R2*W[:,None],rhs*W,rcond=None)[0];W=1/np.sqrt(1+((R2@g-rhs)/2)**2)
            g=np.array([*g,0.])
        FT=g[:2];FR=np.array([[math.cos(g[2]),-math.sin(g[2])],[math.sin(g[2]),math.cos(g[2])]])
        res=max(abs(np.array([-d[1],d[0]])@((FR@(s-FC)+FC+FT)-t)) for p,q,d in H for s,t in zip(p,q));vor=max(abs(np.array([-d[1],d[0]])@(s-t)) for p,q,d in H for s,t in zip(p,q))
        FIT[k]=[round(float(v),2) for v in(*FT,math.degrees(g[2]),vor,res)];print(k,'Lage: x %+.1f z %+.1f m, Drehung %+.3f Grad; quer vorher %.1f nachher %.1f m'%tuple(FIT[k]))
    tr=lambda p:FR@(np.asarray(p)-FC)+FC+FT;xy=lambda b,l:tr(xy0(b,l));dh=math.degrees(math.atan2(FR[1,0],FR[0,0]))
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
        elif c=='20':signs.append((xy(float(t[1]),float(t[2])),float(t[3])+dh,int(t[5]),t[6]))
        elif c=='19':ws.append(xy(float(t[1]),float(t[2])))
    def seg(n,m):
        a,ca,*_=n;b,cb,*_=m;cb=None if cb is None else 2*b-cb;L=np.linalg.norm(b-a)
        if L<.01:return [b]
        if ca is None and cb is None:return [b]
        N=int(np.clip(L/5,4,24));T=(np.arange(N)+1)/N
        if ca is not None and cb is not None:return [(1-t)**3*a+3*(1-t)**2*t*ca+3*(1-t)*t*t*cb+t**3*b for t in T]
        q=ca if ca is not None else cb;return [(1-t)**2*a+2*(1-t)*t*q+t*t*b for t in T]
    PV=[];LN=[];LT=[];im=None;PO=[];CL=[]
    def strip(P,ty):
        bd=50<ty<60;q=ty-50 if bd else ty
        if q not in WID or len(P)<2:return
        if q in(1,7):CL.append(np.array(P))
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
        if k!='KSFO':
            if f['t']=='p' and rings:PO.append((f['s'],rings))
            continue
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
    if k!='KSFO':
        PV,al,inner=flaeche(k,PO,CL,RW,xy if k in('EDDV','EDDR','EDHL','EDDE') else xy0);bd=al.boundary;shapely.prepare(bd);shapely.prepare(al);shapely.prepare(inner)   # Randlichter nur am Rand, nicht mitten auf gefüllter Fläche oder Bahn
        LT=[q for q in LT if q[2] not in(1,4) or not inner.contains(Point(q[:2])) and (not al.contains(Point(q[:2])) or bd.distance(Point(q[:2]))<4)]
    pv=np.array(PV,'<f4').reshape(-1,3);ln=np.array(LN,'<f4').reshape(-1,5);lt=np.array(sorted(set((round(x,1),round(z,1),c) for x,z,c in LT)),'<f4').reshape(-1,3)
    u,inv=np.unique(pv,axis=0,return_inverse=True);u2,inv2=np.unique(ln,axis=0,return_inverse=True)
    h=dict(lat=b0,lon=l0,sg=[[round(float(p[0]),1),round(float(p[1]),1),round(b,1),z,t] for p,b,z,t in signs],ws=[[round(float(p[0]),1),round(float(p[1]),1)] for p in ws])
    buf=b'';
    for n,a_ in(('pv',u.astype('<f4')),('pi',inv.reshape(-1).astype('<u4')),('ln',u2.astype('<f4')),('li',inv2.reshape(-1).astype('<u4')),('lt',lt)):h[n]=[len(buf),a_.size];buf+=a_.tobytes()
    if k in FIT:h['fit']=FIT[k]
    hj=json.dumps(dict(h,tex={}),separators=(',',':')).encode();hj+=b' '*(-(len(hj)+4)%4);raw=struct.pack('<I',len(hj))+hj+buf;open(OUT+'gd_'+k+'.raw','wb').write(raw);import zlib
    print(k,'Flächen',len(pv)//3,'Linien',len(ln)//6,'Lichter',len(lt),'Schilder',len(signs),round(len(zlib.compress(raw,9))/1e6,2),'MB')
    if 0:
        S=4;I=np.full((2000,2000,3),60,np.uint8);c=1000;g=lambda q:np.round((q+[0,0])/S+c).astype(int)
        for t in pv.reshape(-1,3,3):cv2.fillConvexPoly(I,g(t[:,:2]),(120,120,120) if t[0,2]==1 else (165,165,165))
        for t in ln.reshape(-1,3,5):cv2.polylines(I,[g(t[:,:2])],True,(0,220,255) if t[0,4]%50<20 else (255,255,255))
        for x,z,q in lt:cv2.circle(I,tuple(g(np.array([x,z]))),1,[(0,255,0),(255,80,0),(0,140,255),0,(0,0,255)][int(q)],-1)
        cv2.imwrite(f'/tmp/g_{k}.png',I)
for a in APD+[SF]:
    if (len(sys.argv)<2 or a[0] in sys.argv) and a[0] in A and any(l.startswith('110') for l in A[a[0]]):conv(a)
