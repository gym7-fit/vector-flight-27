# flx_<k>.npz/.png/.json -> raw/ai/flx.bin (gepackte Netze aller Muster) + flx.json + flxt_<k>.webp; schreibt das Paket 'flotte' in die Kopie $SIM
import sys,os,json,struct,zlib,hashlib,re,glob,ctypes;sys.path.insert(0,'/home/claude/conv')
import numpy as np;from PIL import Image
import meshoptimizer.optimizer as mo
R='/home/claude/raw/ai/';K='a320 a20n a21n b738 b38m b744 b789 a388 e190 a332 a359 b77w b752 b763 at72 c172'.split()
_L=mo.lib;_V=ctypes.c_void_p;_S=ctypes.c_size_t
for n,a in(('meshopt_optimizeVertexCache',[_V,_V,_S,_S]),):getattr(_L,n).argtypes=a
zz=lambda d:np.where(d>=0,2*d,-2*d-1)
def oct_(n):
    n=n/np.maximum(np.abs(n).sum(1),1e-9)[:,None];x,y,z=n.T;a=np.where(z<0,(1-np.abs(y))*np.sign(x+1e-12),x);b=np.where(z<0,(1-np.abs(x))*np.sign(y+1e-12),y);return np.clip(np.round(np.stack([a,b],1)*127),-127,127).astype(int)
def enc(t,n,o,l,m,ao):
    C=np.concatenate([np.round(t.reshape(-1,3)*400),oct_(n.reshape(-1,3)),np.repeat(o,3)[:,None],np.repeat(l.astype(int)*16+m,3)[:,None],np.round(np.clip(ao.reshape(-1,1),0,1)*15)],1).astype(int);U,ix=np.unique(C,axis=0,return_inverse=True);I=ix.reshape(-1).astype(np.uint32);f=I.reshape(-1,3);f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])];I=np.ascontiguousarray(f.reshape(-1));D=np.zeros_like(I);_L.meshopt_optimizeVertexCache(D.ctypes.data,I.ctypes.data,len(I),len(U));mp=np.full(len(U),-1);c=[];hw=0;od=[]
    for i in D:
        if mp[i]<0:mp[i]=hw;hw+=1;od.append(i)
    J=mp[D];h=np.maximum.accumulate(np.r_[-1,J])[:-1]+1;c=h-J;V=U[od];assert hw<65536;s=[]
    sp=lambda a:s.extend([(a&255).astype(np.uint8).tobytes(),(a>>8).astype(np.uint8).tobytes()])
    for j in range(3):sp(zz(np.diff(V[:,j],prepend=0))&65535)
    for j in(3,4):s.append((np.diff(V[:,j],prepend=0)&255).astype(np.uint8).tobytes())
    for j in(5,6,7):s.append(V[:,j].astype(np.uint8).tobytes())
    sp(c);b=b''.join(s);assert len(b)==hw*11+len(c)*2;return b,hw,len(c)
def main():
    H={};B=b'';sz={}
    for k in K:
        if not os.path.exists(R+f'flx_{k}.npz'):print('fehlt',k);continue
        Z=np.load(R+f'flx_{k}.npz');h=json.load(open(R+f'flx_{k}.json'));h['lod']=[];b0=len(B)
        for i in range(3):b,nv,ni=enc(*[Z[f'{q}{i}'] for q in'tnolma']);h['lod'].append([len(B),nv,ni]);B+=b
        Image.open(R+f'flx_{k}.png').convert('L').save(R+f'flxt_{k}.webp',quality=int(os.environ.get('Q','62')),method=6);sz[k]=(len(zlib.compress(B[b0:],9))//1024,os.path.getsize(R+f'flxt_{k}.webp')//1024,[q[2]//3 for q in h['lod']]);H[k]=h
    open(R+'flx.bin','wb').write(B);json.dump(H,open(R+'flx.json','w'),separators=(',',':'));print(sz);print('Netze',len(zlib.compress(B,9)),'Bilder',sum(v[1] for v in sz.values()))
    S=os.environ.get('SIM')
    if S:
        import binascii
        ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',binascii.crc32(t+d)&0xffffffff);fl=[('mesh.bin',R+'flx.bin')]+[(f'{k}.webp',R+f'flxt_{k}.webp') for k in H];tab={};blob=[];o=0
        for n,p in fl:b=open(p,'rb').read();pad=-o%4;blob.append(b'\0'*pad);o+=pad;tab[n]=[o,len(b)];blob.append(b);o+=len(b)
        h=json.dumps({'typ':H,'tex':tab},separators=(',',':')).encode();h+=b' '*(-(len(h)+4)%4);r=struct.pack('<I',len(h))+h+b''.join(blob);z=b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',1,1,8,0,0,0,0))+ch(b'vfDt',zlib.compress(r,9))+ch(b'IDAT',zlib.compress(b'\0\0'))+ch(b'IEND',b'');q=hashlib.md5(z).hexdigest()[:8]
        for f in glob.glob(S+'/data/flotte-*'):os.remove(f)
        open(S+f'/data/flotte-{q}.png','wb').write(z);p=S+'/boot.js';s=open(p).read();s=re.sub(r'"flotte":\[[^\]]*\]',f'"flotte":[{len(z)},{len(r)},"{q}"]',s);open(p,'w').write(s);print('flotte',len(z)/2**20,'MiB, vorher',1471758/2**20)
if __name__=='__main__':main()
