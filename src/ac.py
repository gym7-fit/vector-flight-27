import re,shlex,sys,numpy as np
# AC3D-Leser: liefert Baum aus Objekten mit globalen Koordinaten
import mapbox_earcut as _ec
def ears(v,R,f):
    # konkave Flächen sauber zerlegen
    if len(R)<4 or f&15:return [R]
    P=v[[q[0] for q in R]];n=np.zeros(3);Q=np.roll(P,-1,0);n=np.cross(P,Q).sum(0);l=np.linalg.norm(n)
    if l<1e-12:return [R]
    n/=l;c=np.cross(Q-P,np.roll(Q,-1,0)-Q)@n
    if (c>=-1e-9*max(1,abs(c).max())).all():return [R]
    a=np.cross(n,[1,0,0] if abs(n[0])<.8 else [0,1,0]);a/=np.linalg.norm(a);b=np.cross(n,a);p2=np.stack([P@a,P@b],1).astype(np.float64)
    t=np.array(_ec.triangulate_float64(p2,np.array([len(R)],np.uint32))).reshape(-1,3)
    if not len(t):return [R]
    o=[]
    for i,j,k in t:
        if np.cross(P[j]-P[i],P[k]-P[i])@n<0:j,k=k,j
        o.append([R[i],R[j],R[k]])
    return o
def load(path):
    L=open(path,encoding='latin-1').read().split('\n');i=0;mats=[]
    def obj(o):
        return dict(name='',tex=None,loc=np.zeros(3),rot=np.eye(3),v=[],s=[],k=[],crease=None,rep=(1,1),off=(0,0),kind='')
    pos=[1]
    def tok(l):
        try:return shlex.split(l)
        except Exception:return l.replace('"','').split()
    while pos[0]<len(L) and L[pos[0]].startswith('MATERIAL'):
        t=tok(L[pos[0]]);d={'name':t[1]}
        for key,n in(('rgb',3),('emis',3),('spec',3),('shi',1),('trans',1)):
            if key in t:j=t.index(key);d[key]=[float(x) for x in t[j+1:j+1+n]]
        mats.append(d);pos[0]+=1
    def parse():
        t=tok(L[pos[0]]);pos[0]+=1;o=obj(0);o['kind']=t[1] if len(t)>1 else ''
        while pos[0]<len(L):
            l=L[pos[0]];t=l.split();pos[0]+=1
            if not t:continue
            k=t[0]
            if k=='name':o['name']=l.split(None,1)[1].strip().strip('"')
            elif k=='texture':o['tex']=l.split(None,1)[1].strip().strip('"') if len(t)>1 else None
            elif k=='texrep':o['rep']=(float(t[1]),float(t[2]))
            elif k=='texoff':o['off']=(float(t[1]),float(t[2]))
            elif k=='crease':o['crease']=float(t[1])
            elif k=='loc':o['loc']=np.array([float(x) for x in t[1:4]])
            elif k=='rot':o['rot']=np.array([float(x) for x in t[1:10]]).reshape(3,3)
            elif k=='data':
                n=int(t[1]);c=0
                while c<n and pos[0]<len(L):c+=len(L[pos[0]].encode('latin-1'))+1;pos[0]+=1
            elif k=='numvert':
                n=int(t[1]);o['v']=np.array([[float(x) for x in q.split()[:3]] for q in L[pos[0]:pos[0]+n]]).reshape(-1,3);pos[0]+=n
            elif k=='numsurf':
                n=int(t[1])
                for _ in range(n):
                    while not L[pos[0]].startswith('SURF'):pos[0]+=1
                    f=int(L[pos[0]].split()[1],16);pos[0]+=1;m=0
                    while not L[pos[0]].startswith('refs'):
                        q=L[pos[0]].split()
                        if q and q[0]=='mat':m=int(q[1])
                        pos[0]+=1
                    r=int(L[pos[0]].split()[1]);pos[0]+=1;R=[]
                    for q in L[pos[0]:pos[0]+r]:
                        a=q.split();R.append((int(a[0]),float(a[1]) if len(a)>1 else 0,float(a[2]) if len(a)>2 else 0))
                    pos[0]+=r;o['s'].extend((f,m,q) for q in ears(o['v'],R,f))
            elif k=='kids':
                for _ in range(int(t[1])):
                    while pos[0]<len(L) and not L[pos[0]].startswith('OBJECT'):pos[0]+=1
                    if pos[0]>=len(L):break
                    o['k'].append(parse())
                return o
        return o
    while not L[pos[0]].startswith('OBJECT'):pos[0]+=1
    root=parse();out=[]
    def walk(o,R,T,par):
        R2=o['rot']@R;T2=o['loc']@R+T
        if len(o['v']) and o['s']:out.append(dict(name=o['name'],par=par,tex=o['tex'],v=o['v']@R2+T2,s=o['s'],crease=o['crease'],rep=o['rep'],off=o['off']))
        for c in o['k']:walk(c,R2,T2,par+[o['name']] if o['name'] else par)
    walk(root,np.eye(3),np.zeros(3),[]);return mats,out
if __name__=='__main__':
    for p in sys.argv[1:]:
        m,o=load(p);print('=====',p,'tris',sum(len(s[2])-2 for x in o for s in x['s']),'objs',len(o))
        for x in o:
            a,b=x['v'].min(0),x['v'].max(0);print(f"{x['name'][:34]:34} {x['tex'] or '-':28.28} t{sum(len(s[2])-2 for s in x['s']):6} [{a[0]:.1f} {a[1]:.1f} {a[2]:.1f}]..[{b[0]:.1f} {b[1]:.1f} {b[2]:.1f}] {'/'.join(x['par'])[:40]}")
