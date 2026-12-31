import sys;sys.path.insert(0,'/home/claude/conv');from scene import *
import export as X
from fgx import find
def stg():
    r=[]
    for f in glob.glob(FG+'Scenery/Objects/w130n30/w12[23]n37/*.stg')+glob.glob(FG+'Scenery/Terrain/w130n30/w12[23]n37/*.stg'):
        for l in open(f,errors='ignore'):
            t=l.split()
            if len(t)<6 or t[0] not in('OBJECT_STATIC','OBJECT_SHARED'):continue
            if re.search(r'pylon|light|radio-medium|vordme|marker|ils|localizer|tractor|sign|KSFO_light|chimney_0[^1]',t[1]):continue
            r.append((t[0],os.path.dirname(f),t[1],*[float(v) for v in t[2:6]]))
    return r
cache={}
def load(k,d,p):
    f=os.path.join(d,p) if k=='OBJECT_STATIC' else FG+p
    if f in cache:return cache[f]
    try:ps=model(f,FG,[lambda q:False])
    except Exception as e:print('!',p,e);ps=[]
    ps=[q for q in ps if len(q['s']) and not re.search(r'light|Light|beacon|halo|flash',q['name'])];cache[f]=ps;return ps
tex={};B=collections.OrderedDict();cnt=0;skip=[]
def gettex(t,d):
    f=None
    for q in(os.path.join(d,t),os.path.join(d,os.path.basename(t))):
        if os.path.isfile(q):f=q;break
    if not f:return None
    if f not in tex:
        im=Image.open(f);im=im.convert('RGBA');al=np.array(im)[...,3];a=(al<200).mean()>.02;n='o%d.webp'%len(tex);s=min(512,max(im.size));im=im.resize((max(8,im.size[0]*s//max(im.size)),max(8,im.size[1]*s//max(im.size))),Image.LANCZOS)
        (im if a else im.convert('RGB')).save(OUT+'obj/'+n,quality=78);tex[f]=(n,a)
    return tex[f]
os.makedirs(OUT+'obj',exist_ok=True);os.system(f'rm -f {OUT}obj/*')
Do=None
pl=0
for k,d,p,lon,lat,el,hd in stg():
    ps=load(k,d,p)
    if not ps:continue
    x0,z0=world(*en(lat,lon))
    if max(abs(x0),abs(z0))>TR*.98:continue
    h=math.radians(hd);pl+=1
    for q in ps:
        r=q.setdefault('tri',X.tri(q))
        if r is None:continue
        P,N,T,C,D=r;
        def w(V,dr=0):
            c,s=math.cos(h),math.sin(h);xs=V[:,0]*c-V[:,1]*s;ye=V[:,0]*s+V[:,1]*c;x,z=world(ye,-xs);return np.column_stack([x,V[:,2],z])
        tx=gettex(q['tex'],q['dir']) if q['tex'] else None
        far=1
        B.setdefault((tx,bool(D.any())),[]).append((w(P)+[x0,el,z0],w(N),T,C[:,:3] if tx is None else np.ones((len(P),3))));cnt+=len(P)//3
print('platziert',pl,'Dreiecke',cnt,'Texturen',len(tex),'Gruppen',len(B))
buf=bytearray();ms=[]
for (tx,ds),v in B.items():
    P,N,T,C=[np.concatenate([g[i] for g in v]) for i in range(4)];q=np.zeros(len(P),dtype=[('p','<f4',3),('n','i1',4),('c','u1',4),('t','<f4',2)]);q['p']=np.round(P,2);q['n'][:,:3]=np.round(N*127);q['c'][:,:3]=np.round(np.clip(C,0,1)*255);q['t']=np.round(T,4)
    U,inv=np.unique(q,return_inverse=True);inv=inv.reshape(-1);ms.append(dict(t=tx[0] if tx else None,a=int(tx[1]) if tx else 0,d=int(ds),v=len(U),i=len(inv),o=len(buf)));buf+=U.tobytes();ms[-1]['io']=len(buf);buf+=inv.astype('<u4').tobytes()
h=json.dumps(ms,separators=(',',':')).encode();h+=b' '*(-len(h)%4);open(OUT+'obj.bin','wb').write(struct.pack('<I',len(h))+h+buf);os.system(f'du -sh {OUT}obj {OUT}obj.bin')
# Hindernisse: Hüllquader je Objekt im Umkreis und hohe Bauten
BX=[]
for k,d,p,lon,lat,el,hd in stg():
    if re.search('bridge|bdg|ggb|track',p):continue
    ps=load(k,d,p);x0,z0=world(*en(lat,lon))
    if not ps or max(abs(x0),abs(z0))>TR*.9:continue
    V=np.concatenate([q['v'] for q in ps]);h=math.radians(hd);c,s=math.cos(h),math.sin(h);xs=V[:,0]*c-V[:,1]*s;ye=V[:,0]*s+V[:,1]*c;x,z=world(ye,-xs)
    if V[:,2].max()+el<8:continue
    BX.append([round(float(v),1) for v in(x0+x.min(),x0+x.max(),z0+z.min(),z0+z.max(),el+V[:,2].max())])
I=json.load(open(OUT+'info.json'));I['box']=BX;json.dump(I,open(OUT+'info.json','w'),separators=(',',':'));print('Hindernisse',len(BX))
# Texturen mit in das Paket
import glob as g_
raw=open(OUT+'obj.bin','rb').read();hl=struct.unpack('<I',raw[:4])[0];ms=json.loads(raw[4:4+hl]);body=bytearray(raw[4+hl:]);tx={}
for f in sorted(g_.glob(OUT+'obj/*.webp')):b=open(f,'rb').read();tx[os.path.basename(f)]=[len(body),len(b)];body+=b
h=json.dumps(dict(mesh=ms,tex=tx),separators=(',',':')).encode();h+=b' '*(-len(h)%4);open(OUT+'obj.bin','wb').write(struct.pack('<I',len(h))+h+body);os.system(f'rm -r {OUT}obj;ls -la {OUT}obj.bin')
