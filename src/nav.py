# Navigationsdaten für den Flugplaner.
# Wegpunkte, Funkfeuer, Luftstraßen: X-Plane/FlightGear-Daten von Robin A. Peel (GPL, Stand 2013)
# SID/STAR/Anflüge: freie Sammlung von Pedro Sousa und Wade Chafe (fg-navaiddata), Frankfurt: D-Sven (GPL); Standplätze: FlightGear TerraSync, mherweg/Airports, D-Sven (GPL)
import gzip,json,re,struct,math,glob,xml.etree.ElementTree as ET
R='/home/claude/raw/nav/';O='/home/claude/raw/navp/'
APD=json.loads(open('/home/claude/sim/airports.js').read().split('const APD=')[1].split(';\n')[0]);RW={a[0]:[n for r in a[5] for n in r[:2]] for a in APD};RW['KSFO']=['28R','10L','28L','10R','01L','19R','01R','19L']
inside=lambda b,l:(35<=b<=72 and -12<=l<=40) or (25<=b<=50 and -130<=l<=-108)
z=lambda f:gzip.open(R+'fgd/Navaids/'+f,'rt',encoding='latin1').read().split('\n')[2:]
P={}  # (Name, lat, lon) -> Art 0 Fix, 1 VOR, 2 NDB
def add(n,b,l,k):
    q=(n,round(b*100),round(l*100))
    if q not in P or P[q][0]==0 and k:P[q]=(k,b,l)
def dig(n):return sum(c.isdigit() for c in n)
for l in z('nav.dat.gz'):
    f=l.split()
    if len(f)>8 and f[0] in('2','3') and inside(float(f[1]),float(f[2])):add(f[7],float(f[1]),float(f[2]),1 if f[0]=='3' else 2)
for l in z('fix.dat.gz'):
    f=l.split()
    if len(f)==3 and inside(float(f[0]),float(f[1])) and not re.match(r'^\d{2,4}[NEWS]',f[2]):add(f[2],float(f[0]),float(f[1]),0)
AW=[]
for l in z('awy.dat.gz'):
    f=l.split()
    if len(f)<10:continue
    a=(f[0],float(f[1]),float(f[2]));b=(f[3],float(f[4]),float(f[5]))
    if inside(*a[1:]) and inside(*b[1:]):AW.append((a,b,f[9],f[6]))
    else:continue
    for n,x,y in(a,b):
        if not any((n,round(x*100)+i,round(y*100)+j) in P for i in(-1,0,1) for j in(-1,0,1)):add(n,x,y,0)
keys=sorted(P);ix={k:i for i,k in enumerate(keys)}
def find(n,x,y):
    for i in(0,-1,1):
        for j in(0,-1,1):
            q=ix.get((n,round(x*100)+i,round(y*100)+j))
            if q is not None:return q
names=sorted({w for *_,w,_ in AW});ni={n:i for i,n in enumerate(names)};seg=set()
for a,b,w,lv in AW:
    i,j=find(*a),find(*b)
    if i is not None and j is not None and i!=j:seg.add((min(i,j),max(i,j),ni[w]))
fb=b''.join(struct.pack('<iiB3x',round(P[k][1]*1e6),round(P[k][2]*1e6),P[k][0]) for k in keys)
open(O+'fix.bin','wb').write(fb);open(O+'fix.txt','w').write(','.join(k[0] for k in keys));open(O+'awy.bin','wb').write(b''.join(struct.pack('<III',*s) for s in sorted(seg)))
# Bahnen wurden umbenannt: nächste heutige Kennung suchen
SP={'EDDP':{'08':'08L','26':'26R','10':'08R','28':'26L'}}
def rmap(ap,n):
    if n in SP.get(ap,{}):return SP[ap][n]
    if n in RW[ap]:return n
    m=re.match(r'(\d+)([LRC]?)',n)
    if not m:return None
    c=[r for r in RW[ap] if min((int(r[:2])-int(m[1]))%36,(int(m[1])-int(r[:2]))%36)<=1]
    e=[r for r in c if r[2:]==m[2]]
    return (e or (c if len(c)==1 else [None]))[0]
def wps(el,tag):
    o=[]
    for w in el:
        if not w.tag.endswith('Waypoint'):continue
        g=lambda t:(w.findtext(t) or '').strip()
        t=g('Type');b,l=float(g('Latitude') or 0),float(g('Longitude') or 0);n=g('Name').strip('()')
        if t in('ConstHdgtoAlt','Hold') or not(b or l) or not n:continue
        alt=int(float(g('Altitude') or 0));sp=int(float(g('Speed') or 0));c={'above':1,'below':-1}.get(g('AltitudeRestriction'),0)
        if o and abs(o[-1][1]-b)+abs(o[-1][2]-l)<1e-4:continue
        o.append([n,round(b,5),round(l,5),alt if alt>0 else 0,c,sp,1 if t=='Runway' else 0])
    return o
PR={}
for ap in RW:
    p=(R+'ds/Airports/E/D/D/EDDF.procedures.xml') if ap=='EDDF' else next(iter(glob.glob(R+f'l0/finished/*/*/*/{ap}.procedures.xml')),None)
    if not p:PR[ap]=[[],[],[]];continue
    A=ET.parse(p).getroot().find('Airport');S=[[],[],[]]
    def rws(e):
        r=e.get('Runways') or ''
        if r in('','All'):return []
        return sorted({x for x in(rmap(ap,q.strip()) for q in r.split(',')) if x})
    for e in A:
        if e.tag=='Sid':
            w=wps(e,0);tr=[[t.get('Name'),wps(t,0)] for t in e if t.tag=='Sid_Transition']
            if w or tr:S[0].append([e.get('Name'),rws(e),w,tr])
        if e.tag=='Star':
            w=wps(e,0);tr=[[t.get('Name'),wps(t,0)] for t in e if t.tag=='Star_Transition']
            if w or tr:S[1].append([e.get('Name'),rws(e),w,tr])
        if e.tag=='Approach':
            m=re.search(r'(\d\d[LRC]?)',e.get('Name'));r=m and rmap(ap,m[1]);w=[]
            for q in wps(e,0):
                if q[6]:break
                w.append(q)
            tr=[[t.get('Name'),wps(t,0)] for t in e if t.tag=='App_Transition']
            if r:S[2].append([e.get('Name').replace(m[1],r),[r],w,tr])
    for s in S[:2]:  # Bahn steckt teils nur im Namen (WLD5M-08, SULU5F.25C)
        for q in s:
            m=re.search(r'[-.](\d\d[LRC]?)$',q[0])
            if m:
                r=rmap(ap,m[1]);l=[r] if r else [x for x in RW[ap] if x[:2]==m[1]]
                if l:q[1]=sorted(set(q[1])&set(l)) or l;q[0]=q[0][:m.start()] if not any(o is not q and o[0]==q[0][:m.start()] and set(o[1])&set(q[1]) for o in s) else q[0]
    for s in S:
        # gleiche Route für mehrere Bahnen zusammenfassen
        d={}
        for q in s:d.setdefault(json.dumps([q[0],q[2],q[3]]),[q,set()])[1].update(q[1])
        s[:]=[[q[0],sorted(r),q[2],q[3]] for q,r in d.values()];s.sort(key=lambda q:q[0])
    PR[ap]=S
ST={}
def deg(t):
    t=t.strip();m=re.match(r'([NSEW])\s*(\d+)\s+([\d.]+)',t)
    if not m:return float(t)
    v=int(m[2])+float(m[3])/60;return -v if m[1] in 'SW' else v
for ap in RW:
    L=[]
    fs=[R+'ds/Airports/E/D/D/EDDF.groundnet.xml'] if ap=='EDDF' else []
    fs+=glob.glob(R+f'ts/Airports/*/*/*/{ap}.groundnet.xml')+glob.glob(R+f'mh/*/*/*/{ap}.groundnet.xml')
    for f in fs:
        try:root=ET.parse(f).getroot()
        except Exception as e:print('!',f,e);continue
        for p in root.iter('Parking'):
            n=((p.get('name') or '')+(p.get('number') or '')).replace('_',' ').strip();n=re.sub(r'(?i)^(gate|stand|ramp|parking|startup.location)\s*','',n).strip() or 'Platz'
            m=re.match(r'^([A-Za-z]*) ?0*(\d.*)$',n);n=(m[1]+m[2] if m else n)[:14]
            b,l=deg(p.get('lat')),deg(p.get('lon'));r=float(p.get('radius') or 20)
            if any(math.hypot((b-q[1])*111320,(l-q[2])*111320*math.cos(math.radians(b)))<14 for q in L):continue
            L.append([n,round(b,6),round(l,6),round(float(p.get('heading') or 0))%360,round(r),{'gate':0,'cargo':1,'ga':2,'mil-cargo':3,'mil-fighter':3}.get(p.get('type') or 'gate',0)])
    L.sort(key=lambda q:[int(t) if t.isdigit() else t for t in re.split(r'(\d+)',q[0])].__repr__());c={}
    for q in L:
        c[q[0]]=c.get(q[0],0)+1
        if c[q[0]]>1:q[0]+=' ('+str(c[q[0]])+')'
    ST[ap]=L
json.dump({'aw':names,'pr':PR,'st':ST},open(O+'nav.json','w'),ensure_ascii=False,separators=(',',':'))
print('Punkte',len(keys),'Abschnitte',len(seg),'Luftstraßen',len(names));
for a in RW:print(a,'SID',len(PR[a][0]),'STAR',len(PR[a][1]),'Anfl',len(PR[a][2]),'Plätze',len(ST[a]),[q[0] for q in ST[a][:4]])
