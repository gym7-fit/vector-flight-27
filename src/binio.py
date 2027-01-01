# raw/air/<typ>.bin lesen und neu schreiben: Netze als Felder V (Eckpunkte, 20 Byte), I (Dreiecke)
import json,struct,numpy as np
R='/home/claude/raw/air/';D=np.dtype([('p','<i2',4),('n','i1',4),('c','u1',4),('t','<u2',2)])
def load(k):
    b=open(R+k+'.bin','rb').read();hl=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+hl]);B=b[4+hl:]
    for m in h['mesh']:m['V']=np.frombuffer(B,D,m['v'],m['o']).copy();m['I']=np.frombuffer(B,'<u4' if m['v']>65535 else '<u2',m['i'],m['io']).reshape(-1,3).astype(np.int64)
    return h
def save(k,h):
    out=[];o=0;M=[]
    def put(b):
        nonlocal o
        p=-o%4;out.append(b'\0'*p+b);r=o+p;o=r+len(b);return r
    for m in h['mesh']:
        if not len(m['I']):continue
        u,i=np.unique(m['I'],return_inverse=True);V=m['V'][u];I=i.reshape(-1);q={x:y for x,y in m.items() if x not in('V','I')};q['v']=len(V);q['i']=len(I);q['o']=put(V.tobytes());q['io']=put(I.astype('<u4' if len(V)>65535 else '<u2').tobytes());M.append(q)
    H=dict(h);H['mesh']=M;j=json.dumps(H,separators=(',',':')).encode();j+=b' '*(-(len(j)+4)%4);open(R+k+'.bin','wb').write(struct.pack('<I',len(j))+j+b''.join(out))
def clip(m,s,sd,xc,zlo=-99,zhi=9,keep=-1):
    """Teil mit sd*x>xc entfernen, Schnittkante mit neuen Punkten; liefert Schnittstrecken (y,z)"""
    V,I=m['V'],m['I'];X=V['p'][:,0]*s*sd-xc;Z=V['p'][:,2]*s;T=X[I];g=(T.max(1)>1e-4)&(Z[I].min(1)>zlo)&(Z[I].max(1)<zhi)
    if not g.any():return np.zeros((0,2,2))
    O=[I[~g]];nv=[];n=len(V);mem={};seg=[]
    def mid(a,b):
        q=(min(a,b),max(a,b))
        if q in mem:return mem[q]
        t=X[a]/(X[a]-X[b]);r=np.zeros((),D)
        for f in('p','n','c','t'):r[f]=np.round(V[a][f]+(V[b][f].astype(float)-V[a][f])*t)
        nv.append(r);mem[q]=n+len(nv)-1;return mem[q]
    at=lambda i:(V[i] if i<n else nv[i-n])['p'][1:3]*s
    add=[]
    for t in I[g]:
        d=X[t];P=[];cut=[]
        for a in range(3):
            i,j=t[a],t[(a+1)%3]
            if d[a]<=1e-4:P.append(i)
            if (d[a]>1e-4)!=(d[(a+1)%3]>1e-4):
                if abs(d[a])<=1e-4:cut.append(i);continue
                if abs(d[(a+1)%3])<=1e-4:cut.append(j);continue
                q=mid(i,j);P.append(q);cut.append(q)
        for a in range(1,len(P)-1):add.append((P[0],P[a],P[a+1]))
        if len(cut)==2:seg.append([at(cut[0]),at(cut[1])])
    if add:O.append(np.array(add))
    m['V']=np.concatenate([V,np.array(nv,D)]) if nv else V;m['I']=np.concatenate(O);return np.array(seg).reshape(-1,2,2)
