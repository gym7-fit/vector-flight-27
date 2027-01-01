import os,sys,numpy as np,xml.etree.ElementTree as ET
from ac import load
# Liest FlightGear-Modell-XML rekursiv: Teile + geordnete Animationsketten
class M:pass
def readxml(p,root):
    t=ET.parse(p).getroot();inc=t.get('include')
    if inc:
        q=find(inc,p,root)
        if q:
            r=readxml(q,root)
            for c in list(r):t.append(c)
    for e in list(t):
        if e.get('include') and e.get('omit-node'):
            q=find(e.get('include'),p,root)
            if q:
                for c in list(readxml(q,root)):t.append(c)
    return t
def find(path,base,root):
    path=path.strip()
    for q in [os.path.join(os.path.dirname(base),path),os.path.join(root,path.split('/',2)[2]) if path.startswith('Aircraft/') and path.count('/')>=2 else '',os.path.join(root,path)]:
        if q and os.path.isfile(q):return q
        # Groß-/Kleinschreibung
        if q and os.path.isdir(os.path.dirname(q)):
            for f in os.listdir(os.path.dirname(q)):
                if f.lower()==os.path.basename(q).lower():return os.path.join(os.path.dirname(q),f)
def num(e,k,d=0.):
    c=e.find(k) if e is not None else None
    try:return float(c.text)
    except Exception:return d
def off(e):
    if e is None:return np.eye(4)
    T=np.eye(4);T[:3,3]=[num(e,'x-m'),num(e,'y-m'),num(e,'z-m')]
    h,p,r=[np.radians(num(e,k)) for k in('heading-deg','pitch-deg','roll-deg')]
    def R(a,ax):
        c,s=np.cos(a),np.sin(a);i,j=[(1,2),(2,0),(0,1)][ax];m=np.eye(4);m[i,i]=c;m[j,j]=c;m[i,j]=-s;m[j,i]=s;return m
    return T@R(h,2)@R(p,1)@R(r,0)
# FG-Modellachsen: x hinten, y rechts, z oben. AC: (x,y,z)->(x,-z,y)
def ac2fg(v):return np.stack([v[:,0],-v[:,2],v[:,1]],1)
def model(p,root,log,depth=0):
    parts=[]
    if p.lower().endswith('.ac'):
        mats,obs=load(p)
        for o in obs:parts.append(dict(name=o['name'],par=list(o['par']),v=ac2fg(o['v']),s=o['s'],tex=o['tex'],dir=os.path.dirname(p),mats=mats,crease=o['crease'],rep=o['rep'],off=o['off'],an=[],file=os.path.basename(p)))
        return parts
    if not p.lower().endswith('.xml'):return parts
    t=readxml(p,root);pe=t.find('path')
    if pe is not None and pe.text:
        q=find(pe.text,p,root)
        if q:parts+=model(q,root,log,depth+1)
    for m in t.findall('model'):
        pe=m.find('path')
        if pe is None or not pe.text:continue
        q=find(pe.text,p,root)
        if not q:log.append('fehlt '+pe.text);continue
        if log and log[0](q):continue
        sub=model(q,root,log,depth+1);nm=(m.findtext('name') or '').strip();parts+=xf(sub,off(m.find('offsets')),nm)
    O=off(t.find('offsets'))
    an=[]
    for a in t.findall('animation'):
        ty=(a.findtext('type') or '').strip();names=[(x.text or '').strip() for x in a.findall('object-name')]
        an.append((ty,names,a))
    grp={(a.findtext('name') or '').strip():set(ns) for ty,ns,a in an if not ty and a.find('name') is not None}
    for x in parts:
        names=[x['name']]+x['par'];ch=[];gs=[]
        for _ in range(3):
            for g,m in grp.items():
                if g not in gs and m&set(names+gs):gs.append(g)
        x['grp']=gs
        for want in (1,0):
          for ty,ns,a in an:
            if bool(set(ns)&set(gs)&set(grp))!=bool(want):continue
            if want and set(ns)&set(gs):
                ch.append(dec(ty,a,gs,parts));continue
            hit=[n for n in ns if n in names]
            if hit or (not ns and ty in('rotate','translate','spin')):ch.append(dec(ty,a,names,parts))
        x['an']=[c for c in ch if c]+x['an']
    return xf(parts,O,None)
def xf(ps,M,nm):
    I=np.allclose(M,np.eye(4))
    for x in ps:
        if nm:x['par']=[nm]+x['par']
        if I:continue
        x['v']=x['v']@M[:3,:3].T+M[:3,3]
        for a in x['an']:
            if 'ax' in a:a['ax']=M[:3,:3]@a['ax']
            if 'c' in a:a['c']=M[:3,:3]@a['c']+M[:3,3]
    return ps
def dec(ty,a,names,parts):
    r=dict(t=ty,p=(a.findtext('property') or '').strip())
    if ty=='select':
        c=a.find('condition');r['cond']=ET.tostring(c,encoding='unicode') if c is not None else '';return r
    if ty not in('rotate','translate','spin','scale'):return None
    ax=a.find('axis');v=np.zeros(3);c=None
    if ax is not None:
        on=ax.findtext('object-name')
        if on:
            for q in parts:
                if q['name']==on.strip():
                    P=q['v'];i,j=np.unravel_index(np.argmax(((P[:,None]-P[None])**2).sum(-1)) if len(P)<400 else 0,(len(P),len(P)));v=P[j]-P[i];c=(P[i]+P[j])/2;break
        elif ax.find('x1-m') is not None:
            p1=np.array([num(ax,k+'1-m') for k in'xyz']);p2=np.array([num(ax,k+'2-m') for k in'xyz']);v=p2-p1;c=p1
        else:v=np.array([num(ax,k) for k in'xyz'])
    ce=a.find('center')
    if ce is not None:c=np.array([num(ce,k+'-m') for k in'xyz'])
    n=np.linalg.norm(v)
    if n<1e-9:return None
    r['ax']=v/n;r['c']=np.zeros(3) if c is None else c
    r['f']=num(a,'factor',1.);r['o']=num(a,'offset-deg' if ty!='translate' else 'offset-m',0.)
    it=a.find('interpolation')
    if it is not None:r['i']=[[num(e,'ind'),num(e,'dep')] for e in it.findall('entry')]
    for k in('min-deg','max-deg','min-m','max-m'):
        if a.find(k) is not None:r[k[:3]]=num(a,k)
    return r
