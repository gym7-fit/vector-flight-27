# Echte Flughafenmodelle (FlightGear-Szenerie: D-ECHO/CentralEuropeCustomScenery, D-Sven/Frankfurt, FGData; GPL) je Flughafen zu einem Paket
import sys,os,re,math,json,struct,collections,numpy as np,cv2
sys.path.insert(0,'/home/claude/conv')
import export as X
from fgx import model
from stg import objs,APD
from PIL import Image
FG='/home/claude/raw/nav/fgd/';TG='/home/claude/raw/nav/tg/';FG2='/home/claude/fgdata/';OUT='/home/claude/raw/airp/';os.makedirs(OUT,exist_ok=True)
SKIP=re.compile(r'pylon|ils\.xml|localizer|marker|vordme|ndb|beacon|windturbine|helipad_|pos_lamp|lamp_shine|billboard-tree|line_trees|[Tt]ree|RGL|sign|schild|buoy|Fence|fence|VDGS|worker|person|people|cow|sheep|glider|Aircraft|rafale|B737\.|A3\d\d|crj_fin|solar_park|windsock|safety_traffic|apt-light|papi|PAPI|radio-|hatchback|van_|pickup|minibus|Werder|stadion|arena|messe|Ueberseering|Kapstadtring|Edeka|planetarium|Maritim_Hotel|germansemi|zone_maisons|dragon|grdimmeuble|skyscraper|blast_deflector_rw|EC-135|helicopter|heli|container\.|Groundmarker|HalfRunway|LINT|dodge|truck|Truck|bus-|Bus|citerne|motorhome|trailer|vehicle|Vehicle|stairs|tug|bollard|cabinet|grit|lit\.xml|light\.xml|LightPole|light-pole|StreetLamp',re.I)
LAMP=re.compile(r'apronlamp|lamppost|apronv20|eddf_lamp',re.I)
def path(o):
    if 'STATIC' in o[0]:return o[7]
    for r in(TG,FG2,FG):
        if os.path.isfile(r+o[1]):return r+o[1]
    return None
need=set()
if '--need' in sys.argv:
    for a in APD:
        for o in objs(a):
            if 'SHARED' in o[0] and not SKIP.search(o[1]) and not path(o):need.add(o[1])
    print('\n'.join(sorted(need)));sys.exit()
cache={}
def load(f,root):
    if f in cache:return cache[f]
    try:ps=model(f,root,[lambda q:False])
    except Exception as e:print('!',os.path.basename(f),repr(e)[:120]);ps=[]
    ps=[q for q in ps if len(q['s']) and not re.search(r'light|beacon|halo|flash|glow|night|shadow|LOD.?low',q['name'],re.I)];cache[f]=ps;return ps
def build(a,MAXT=1024):
    r=a[5][0];b0=(r[2]+r[4])/2;l0=(r[3]+r[5])/2;k=math.cos(math.radians(b0));tex={};G=collections.OrderedDict();O=[];tot=0;lamps=[];miss=collections.Counter()
    def gt(t,d):
        f=next((q for q in(os.path.join(d,t),os.path.join(d,os.path.basename(t)),TG+t,FG2+t,FG+t) if os.path.isfile(q)),None)
        if not f:miss[t]+=1;return None
        if f not in tex:
            try:im=Image.open(f);im=im.convert('RGBA')
            except Exception as e:miss[t]+=1;tex[f]=None;return None
            A=np.array(im);al=(A[...,3]<200).mean()>.02;n='t%d.webp'%len(tex);s=min(MAXT,max(im.size));im=im.resize((max(8,im.size[0]*s//max(im.size)),max(8,im.size[1]*s//max(im.size))),Image.LANCZOS);import io;b=io.BytesIO();(im if al else im.convert('RGB')).save(b,'WEBP',quality=80);tex[f]=(n,bool(al),b.getvalue())
        return tex[f]
    used=0;GR=np.zeros((2200,2200),np.uint8)
    for o in sorted(objs(a),key=lambda o:'SHARED' in o[0]):
        e=(o[3]-l0)*111412.84*k*1.0;n=(o[2]-b0)*111132.95;h=math.radians(o[5]);e=math.radians(o[3]-l0)*6378137*k/math.sqrt(1-.00669438*math.sin(math.radians(b0))**2)
        if LAMP.search(o[1]):
            lamps.append([round(e,1),round(-n,1),16 if '16' in o[1] else 22]);continue
        if SKIP.search(o[1]):continue
        f=path(o)
        if not f:continue
        ps=load(f,TG if 'SHARED' in o[0] else os.path.dirname(o[7])+'/')
        if not ps:continue
        V=np.concatenate([q['v'] for q in ps]);sz=V.max(0)-V.min(0)
        if max(sz)<3.5 or max(sz)>1500:continue
        c,s=math.cos(h),math.sin(h);oi=len(O);T0=tot;hmax=V[:,2].max()
        def w(V):xs=V[:,0]*c-V[:,1]*s;ye=V[:,0]*s+V[:,1]*c;return np.column_stack([ye,V[:,2],xs])  # x Ost, y oben, z Süd
        for q in ps:
            R=q.setdefault('tri',X.tri(q))
            if R is None:continue
            P,N,T,C,D=R;tx=gt(q['tex'],q['dir']) if q['tex'] else None;W=w(P)+[e,0,-n]
            G.setdefault((tx[0] if tx else None,tx[1] if tx else False,bool(D.any())),[]).append((oi,W,w(N),T,C[:,:3] if tx is None else np.ones((len(P),3))));tot+=len(P)//3
            if hmax>4.5 and not re.search('jetway|jetbridge|lamp|bridge|glass|tacan',o[1],re.I):
                Q=W.reshape(-1,3,3);Q=Q[Q[:,:,1].max(1)>3]
                for p in np.round((Q[:,:,[0,2]]+4400)/4*16).astype(np.int32):cv2.fillConvexPoly(GR,p,1,cv2.LINE_8,4)
        if tot==T0:continue
        O.append(dict(n=os.path.basename(o[1]).rsplit('.',1)[0],x=round(e,1),z=round(-n,1),h=round(float(hmax),1),e=round(o[4],1),r=round(float(np.hypot(V[:,0],V[:,1]).max()),1),g=int('AGL' in o[0])));used+=1
    buf=bytearray();ms=[]
    for(tx,al,ds),v in G.items():
        seg=[];VV=[];II=[];nv=0;by=collections.OrderedDict()
        for g in v:by.setdefault(g[0],[]).append(g)
        for oi,gs in by.items():
            P,N,T,C=[np.concatenate([g[i] for g in gs]) for i in(1,2,3,4)];q=np.zeros(len(P),dtype=[('p','<f4',3),('n','i1',4),('c','u1',4),('t','<f4',2)]);q['p']=np.round(P,2);q['n'][:,:3]=np.round(N*127);q['c'][:,:3]=np.round(np.clip(C,0,1)*255);q['t']=np.round(T,4);U,inv=np.unique(q,return_inverse=True);VV.append(U);II.append(inv.reshape(-1)+nv);seg.append([oi,nv,len(U)]);nv+=len(U)
        U=np.concatenate(VV);inv=np.concatenate(II);ms.append(dict(t=tx,a=int(al),d=int(ds),v=len(U),i=len(inv),o=len(buf),s=seg));buf+=U.tobytes();ms[-1]['io']=len(buf);buf+=inv.astype('<u4').tobytes()
    tb={}
    for v in tex.values():
        if v:
            while len(buf)%4:buf+=b'\0'
            tb[v[0]]=[len(buf),len(v[2])];buf+=v[2]
    GR=cv2.dilate(GR,np.ones((3,3),np.uint8));mo=len(buf);buf+=np.packbits(GR,bitorder='little').tobytes()
    hd=dict(mask=[mo,2200,4],mesh=ms,tex=tb,obj=O,lamp=lamps,lat=b0,lon=l0);hj=json.dumps(hd,separators=(',',':')).encode();hj+=b' '*(-(len(hj)+4)%4)
    import zlib
    raw=struct.pack('<I',len(hj))+hj+bytes(buf);(used and open(OUT+'ap_'+a[0]+'.raw','wb').write(raw));print(a[0],'Objekte',used,'Dreiecke',tot,'Texturen',len(tb),'Lampen',len(lamps),round(len(zlib.compress(raw,9))/1e6,2),'MB','fehlende Bilder',miss.most_common(4),[o['n'] for o in O][:12])
if __name__=='__main__':
    for a in APD:
        if len(sys.argv)<2 or a[0] in sys.argv:build(a)
