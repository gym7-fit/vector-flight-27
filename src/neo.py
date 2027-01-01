# A320neo und A321neo aus dem A320-family-Modell (GPL): LEAP-1A, Sharklets; A321neo mit zwei Rumpfsegmenten verlängert
import sys,copy;sys.path.insert(0,'/home/claude/conv');sys.argv=sys.argv[:1]+sys.argv[1:]
import export as X
from export import *
class K(str):
    def __new__(c,b,n):o=str.__new__(c,b);o.n=n;return o
    def __format__(s,f):return s.n
def parts(eng='CFM'):
    X.CF['a320']=dict(X.CF['a320'],xml=f'legoboyvdlp/a320-family/Models/A320neo-{eng}.xml')
    return build('a320')

def clip(v,S,c,side):
    """Polygone an der Ebene x=c schneiden; side -1 behält x<c, +1 behält x>c"""
    V=list(map(tuple,v));o=[]
    for f,m,R in S:
        d=[(v[r[0]][0]-c)*side for r in R]
        if min(d)>=-1e-6:o.append((f,m,list(R)));continue
        if max(d)<=1e-6:continue
        Q=[]
        for i in range(len(R)):
            a,b=R[i],R[(i+1)%len(R)];x,y=d[i],d[(i+1)%len(R)]
            if x>=0:Q.append(a)
            if (x>0)!=(y>0) and abs(x-y)>1e-9:
                t=x/(x-y)
                if 0<t<1:p=v[a[0]]*(1-t)+v[b[0]]*t;V.append(tuple(p));Q.append((len(V)-1,a[1]*(1-t)+b[1]*t,a[2]*(1-t)+b[2]*t))
        if len(Q)>2:o.append((f,m,Q))
    return np.array(V),o
def bay(p,a,b):v,s=clip(p['v'],p['s'],a,1);return clip(v,s,b,-1)
def stretch(ps,c1,w1,n1,c2,w2,n2):
    L1,L2=w1*n1,w2*n2;out=[]
    def mv(p,d):
        p['v']=p['v']+[d,0,0]
        for a in p['A']:a['c']=list(np.array(a['c'])+[d,0,0]) if a.get('c') is not None else a.get('c')
    for p in ps:
        lo,hi=p['v'][:,0].min(),p['v'][:,0].max();m=(lo+hi)/2
        if not((lo<c1-1e-3<hi-2e-3 or lo<c2-1e-3<hi-2e-3) and hi-lo>1.2 and len(p['s'])>0):mv(p,-L1 if m<c1 else L2 if m>c2 else 0);out.append(p);continue
        V=[];S=[]
        def add(v,s,d):
            k=sum(map(len,V));V.append(v+[d,0,0]);S.extend((f,mt,[(r[0]+k,r[1],r[2]) for r in R]) for f,mt,R in s)
        add(*clip(p['v'],p['s'],c1,-1),-L1);add(*bay(p,c1,c2),0);add(*clip(p['v'],p['s'],c2,1),L2)
        b=bay(p,c1-w1,c1);[add(*b,-i*w1) for i in range(n1)] if len(b[1]) else 0;b=bay(p,c2-w2,c2);[add(*b,(i+1)*w2) for i in range(n2)] if len(b[1]) else 0
        p['v']=np.concatenate(V);p['s']=S;out.append(p);print('gestreckt',p['name'],len(S))
    return out
def prep(ps):
    for p in ps:
        if p['file'].startswith('CFMLEAP'):
            if 'Pylon' not in p['name']:p['ec']=5.63
            if 'Intake' in p['name'] or 'Exhaust' in p['name']:p['met']='m'
    return ps
if __name__=='__main__':
    X.main(K('a320','a20n'),prep(parts()),'a20n')
    X.main(K('a320','a21n'),stretch(prep(parts()),-9.188,.537,8,5.46,.562,5),'a21n')
