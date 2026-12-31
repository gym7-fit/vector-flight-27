import gzip,struct,glob,collections,sys,re,os,math,json,numpy as np,cv2
sys.path.insert(0,'/home/claude/conv');import fgx
from fgx import model
from PIL import Image
from scipy import ndimage as ndi
FG='/home/claude/fgdata/';OUT='/home/claude/sim/sfo/';os.makedirs(OUT,exist_ok=True)
LAT0,LON0,CRS=37.621136,-122.375264,math.radians(297.90)
TR=44000
a=6378137.;e2=6.69437999014e-3
s=math.sin(math.radians(LAT0));RN=a/math.sqrt(1-e2*s*s);RM=a*(1-e2)/(1-e2*s*s)**1.5
def en(lat,lon):return np.radians(lon-LON0)*RN*np.cos(np.radians((lat+LAT0)/2)),np.radians(lat-LAT0)*RM
def world(E,N):c,q=math.cos(CRS),math.sin(CRS);return E*c-N*q,-(E*q+N*c)   # x rechts, z hinten
def geo(P):
    x,y,z=P.T;lon=np.degrees(np.arctan2(y,x));p=np.hypot(x,y);la=np.arctan2(z,p*(1-e2))
    for _ in range(5):n=a/np.sqrt(1-e2*np.sin(la)**2);h=p/np.cos(la)-n;la=np.arctan2(z,p*(1-e2*n/(n+h)))
    return np.degrees(la),lon,h
def btg(f):
    d=gzip.open(f).read();o=0
    def r(fmt):
        nonlocal o;v=struct.unpack_from('<'+fmt,d,o);o+=struct.calcsize('<'+fmt);return v
    r('II');n,=r('H');O=[]
    for _ in range(n):
        t,=r('B');np_,ne=r('HH');P={};E=[]
        for _ in range(np_):pt,nb=r('BI');P[pt]=d[o:o+nb];o+=nb
        for _ in range(ne):nb,=r('I');E.append(d[o:o+nb]);o+=nb
        O.append((t,P,E))
    C=None;V=None;T=[];L=[]
    for t,P,E in O:
        if t==0:C=np.array(struct.unpack('<3d',E[0][:24]))
        elif t==1:V=np.frombuffer(E[0],'<f4').reshape(-1,3)
        elif t>=9:
            m=P.get(0,b'?').decode();ty=P[1][0] if 1 in P else (1 if t==9 else 9);st=bin(ty).count('1')
            for e in E:
                q=np.frombuffer(e,'<u2').reshape(-1,st)[:,0]
                if t==9:L.append((m,q))
                elif t==10:T.append((m,q.reshape(-1,3)))
                elif t==11:T.append((m,np.array([(q[i],q[i+1],q[i+2]) for i in range(len(q)-2)])))
                elif t==12:T.append((m,np.array([(q[0],q[i],q[i+1]) for i in range(1,len(q)-1)])))
    la,lo,h=geo(V.astype(float)+C);x,z=world(*en(la,lo));return np.column_stack([x,h,z]),T,L
CL={'Urban':1,'BuiltUpCover':1,'EvergreenForest':2,'DeciduousForest':3,'MixedForest':2,'GrassCover':4,'ScrubCover':5,'IrrCrop':6,'DryCrop':6,'Marsh':7,'FloodLand':7,'Sand':8,'BarrenCover':9,'GolfCourse':10,'Freeway':11,'Road':12,'Railroad':13,'Airport':14,'Grass':14,'Ocean':20,'Lake':21,'Stream':22,'Canal':22,'Hole':4,'Default':4}
def cls(m):
    if m in CL:return CL[m]
    if m.startswith('pc_'):return 16
    if m.startswith('pa_') :return 15
    return 4
def main():
    tiles=[]
    for f in glob.glob(FG+'Scenery/Terrain/w130n30/w12[23]n37/*.btg.gz'):
        P,T,L=btg(f)
        if (np.abs(P[:,[0,2]]).max(1)<TR*1.25).any():tiles.append((os.path.basename(f)[:-7],P,T,L))
    print('Kacheln',len(tiles),'Dreiecke',sum(len(t) for _,_,T,_ in tiles for _,t in T))
    def raster(R,N,want=None,cx=0,cz=0):
        H=np.full((N,N),np.nan,np.float32);C=np.zeros((N,N),np.uint8);k=N/(2*R)
        order=sorted(tiles,key=lambda q:not q[0].isdigit())
        for nm,P,T,_ in sorted(tiles,key=lambda q:0 if q[0].isdigit() else 1):
            U=np.column_stack([(P[:,0]-cx+R)*k,(P[:,2]-cz+R)*k]);
            for m,t in T:
                c=cls(m);X=U[t];Y=P[t][:,:,1];ok=(X.max(1)>0).all(1)&(X.min(1)<N).all(1)
                for q,y in zip(X[ok],Y[ok]):
                    cv2.fillConvexPoly(C,np.round(q*256).astype(np.int32),c,cv2.LINE_8,8)
                    x0,y0=np.maximum(np.floor(q.min(0)-.5).astype(int),0);x1,y1=np.minimum(np.ceil(q.max(0)+.5).astype(int),N-1)
                    if x1<x0 or y1<y0:continue
                    d=(q[1,1]-q[2,1])*(q[0,0]-q[2,0])+(q[2,0]-q[1,0])*(q[0,1]-q[2,1])
                    if abs(d)<1e-9:continue
                    gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5);a_=((q[1,1]-q[2,1])*(gx-q[2,0])+(q[2,0]-q[1,0])*(gy-q[2,1]))/d;b_=((q[2,1]-q[0,1])*(gx-q[2,0])+(q[0,0]-q[2,0])*(gy-q[2,1]))/d;e=1e-3;w=(a_>=-e)&(b_>=-e)&(a_+b_<=1+e)
                    H[y0:y1+1,x0:x1+1][w]=(a_*y[0]+b_*y[1]+(1-a_-b_)*y[2])[w]
        return H,C
    no,ni=4096,3000;Ro,Ri=TR,9000
    Ho,Co=raster(Ro,no);Hi,Ci=raster(Ri,ni);print('Raster fertig',np.isnan(Ho).mean().round(3),np.isnan(Hi).mean().round(3))
    miss=np.isnan(Ho);
    # außerhalb der Daten: Klassen/Höhen der nächsten Zelle
    ix=ndi.distance_transform_edt(miss,return_distances=False,return_indices=True);Hn=Ho[ix[0],ix[1]];g=(np.arange(no)+.5)/no*2*Ro-Ro;XX,ZZ=np.meshgrid(g,g);c_,q_=math.cos(CRS),math.sin(CRS);EE=XX*c_-ZZ*q_;NN=-XX*q_-ZZ*c_;la=LAT0+np.degrees(NN/RM);lo=LON0+np.degrees(EE/(RN*math.cos(math.radians(LAT0))))
    nor=miss&(la>37.995)&(lo>-122.98);oc=miss&~nor;dN=np.maximum(la-38,0)*111000;Co[nor]=np.where((XX[nor]*.0007+ZZ[nor]*.0004).astype(int)%3==0,5,4);Ho[nor]=ndi.gaussian_filter(Hn,40)[nor]*np.exp(-dN[nor]/30000);Co[oc]=20;Ho[oc]=0
    m2=np.isnan(Hi)
    if m2.any():ix=ndi.distance_transform_edt(m2,return_distances=False,return_indices=True);Hi=Hi[ix[0],ix[1]];Ci=Ci[ix[0],ix[1]]
    np.savez('/tmp/sfo.npz',Ho=Ho,Co=Co,Hi=Hi,Ci=Ci)
    # Höhe mit Seetiefe aus Uferabstand
    def depth(H,C,px):
        w=C==20;d=ndi.distance_transform_edt(w)*px;l=ndi.distance_transform_edt(~w)*px;H=np.where(w,-np.minimum(.4+d*.05,60),np.maximum(H,np.minimum(1.0+l*.03,2.6)));return H
    Do=depth(ndi.gaussian_filter(Ho,.6),Co,2*Ro/no);Di=depth(ndi.gaussian_filter(Hi,.8),Ci,2*Ri/ni)
    N=440;ta=.17;t=np.linspace(-1,1,N+1);W=TR*(ta*t+(1-ta)*t**3)
    def samp(H,R,X,Z):n=H.shape[0];return ndi.map_coordinates(H,[(Z+R)/(2*R)*n-.5,(X+R)/(2*R)*n-.5],order=1,mode='nearest')
    X,Z=np.meshgrid(W,W);G=samp(Do,Ro,X,Z);I=samp(Di,Ri,X,Z);b=np.clip((8600-np.maximum(np.abs(X),np.abs(Z)))/800,0,1);G=G*(1-b)+I*b
    RL=11843*.3048/2;print('Pistenlänge',RL*2,'Platzhöhe',samp(Di,Ri,np.array([0,0,0.]),np.array([-RL+60,0,RL-60])))
    (np.round((G+100)*20).clip(0,65535).astype('<u2')).tofile(OUT+'h.bin')
    # Luftbild-Grundfarbe
    col={1:(118,118,104),2:(44,54,30),3:(58,70,40),4:(150,134,86),5:(96,92,58),6:(120,128,74),7:(76,84,58),8:(196,176,136),9:(138,126,106),10:(84,122,56),11:(92,92,92),12:(98,96,92),13:(104,96,86),14:(122,122,72),15:(84,85,87),16:(140,139,134),20:(40,66,74),21:(38,58,62),22:(52,70,66),0:(110,104,76)}
    def tint(C,px,H):
        L=np.zeros((23,3),np.float32)
        for k,v in col.items():L[k]=v
        H=ndi.gaussian_filter(H,40/px);A=L[C];n=C.shape[0];r=np.random.RandomState(3)
        def ns(sc):q=r.rand(max(4,int(n*px/sc)),max(4,int(n*px/sc))).astype(np.float32);return cv2.resize(q,(n,n),interpolation=cv2.INTER_CUBIC)-.5
        v=ns(3000)*.22+ns(900)*.2+ns(260)*.16;A*= (1+v)[...,None];h=ns(2200)*26;nat=np.isin(C,[4,5,2,3,14]);A[...,0]+=h*nat;A[...,2]-=h*.5*nat
        urb=C==1;q=ns(700)*24;A+= (q*urb)[...,None]*np.array([1.1,1,.85])
        gy,gx=np.gradient(H,px);S=np.clip(1+(gx*.35+gy*.2),.72,1.25);A*=S[...,None]
        # Hänge im Schatten grüner, Kämme trockener
        sl=np.hypot(gx,gy);A[...,1]+=np.clip(sl*26,0,10)*nat
        for k,w in((11,1),(12,1)):pass
        return np.clip(A,0,255).astype(np.uint8)
    Image.fromarray(tint(Co,2*Ro/no,Ho)).save(OUT+'macro.webp',quality=80,method=5)
    Image.fromarray(tint(Ci,2*Ri/ni,Hi)).save(OUT+'macroi.webp',quality=82,method=5)
    M=np.zeros((2048,2048,3),np.uint8);C2=cv2.resize(Co,(2048,2048),interpolation=cv2.INTER_NEAREST);M[...,0]=255*(C2==1);M[...,1]=255*np.isin(C2,[2,3]);M[...,2]=255*np.isin(C2,[4,5,6,7,9,10,14]);Image.fromarray(M).save(OUT+'mask.png',optimize=True)
    # Flughafen: 2,2 km Halbseite
    Ra=2500;Ha,Ca=raster(Ra,2500);A=np.zeros((2500,2500,3),np.uint8);A[...,0]=255*(Ca==15);A[...,1]=255*(Ca==16);A[...,2]=255*np.isin(Ca,[14,4]);A=cv2.GaussianBlur(A,(3,3),0);Image.fromarray(cv2.resize(A,(2048,2048),interpolation=cv2.INTER_AREA)).save(OUT+'apt.png',optimize=True)
    # Pisten
    R=[]
    for la,lo,c,ln,wd in((37.621136,-122.375264,117.90,11843,200),(37.618500,-122.374525,117.91,10577,200),(37.617321,-122.373750,27.71,8651,200),(37.618095,-122.376161,27.70,7502,200)):
        x,z=world(*en(la,lo));R.append([round(float(x),1),round(float(z),1),round(math.radians(c)+math.pi-CRS,5),round(ln*.1524,1),round(wd*.1524,1)])
    # Befeuerung
    LC={'RWY_WHITE_LIGHTS':0,'RWY_WHITE_MEDIUM_LIGHTS':0,'RWY_GREEN_LIGHTS':1,'RWY_RED_LIGHTS':2,'RWY_RED_MEDIUM_LIGHTS':2,'RWY_YELLOW_LIGHTS':3,'RWY_BLUE_TAXIWAY_LIGHTS':4,'RWY_GREEN_TAXIWAY_LIGHTS':5,'RWY_SEQUENCED_LIGHTS':6}
    LI=[]
    for nm,P,T,L in tiles:
        for m,q in L:
            if m in LC:
                for i in q:
                    x,y,z=P[i];k=LC[m]
                    if abs(x)<TR*.6 and abs(z)<TR*.6 and not(k==5 and i%2):LI.append((round(float(x),1),round(float(y),1),round(float(z),1),k))
    LI=sorted(set(LI));print('Lichter',len(LI));np.array([(x,y,z,k) for x,y,z,k in LI],'<f4').tofile(OUT+'lights.bin')
    json.dump(dict(R=TR,N=N,ta=ta,Ri=Ri,Ra=Ra,runways=R,el=round(float(samp(Di,Ri,np.array([0.]),np.array([0.]))[0]),2),crs=CRS),open(OUT+'info.json','w'));print(open(OUT+'info.json').read())
    T_=FG+'Textures.high/Terrain/'
    for o,n in(('d_city','city1'),('d_city2','city2'),('d_forest','deciduous1'),('d_grass','shrub1')):Image.open(T_+n+'.png').convert('RGB').resize((1024,1024),Image.LANCZOS).save(OUT+o+'.webp',quality=84)
    Image.open(FG+'Textures/Terrain/asphalt.png').convert('RGB').save(OUT+'d_asph.webp',quality=85)
    os.system(f'ls -la {OUT}')
if __name__=='__main__':main()
