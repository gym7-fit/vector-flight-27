# Kabinenfenster: Mittelpunkte aus der Detailkarte (Rot) bzw. den Scheibennetzen bestimmen, als h['win'] ablegen; gemalte Fenster aus der Bemalung entfernen (der Shader zeichnet sie mit Rahmen und Tiefe neu)
import sys,cv2,numpy as np;sys.path.insert(0,'/home/claude/conv')
from binio import *;from PIL import Image;from scipy import ndimage as ndi
MT={'a320':'a320_fusemain','a20n':'a20n_fusemain','a21n':'a21n_fusemain','b738':'b738_737800','b38m':'b38m_737800','b744':'b744_boe','b789':'b789_7879','a388':'a388_fwwdd'}
HY={'a320':(.42,1.25),'a20n':(.42,1.25),'a21n':(.42,1.25),'b738':(.3,.9),'b38m':(.2,.8),'b744':(-.2,.9),'b789':(.5,1.3),'a388':(-.4,.9)}
UP={'b744':(2.55,3.3),'a388':(2.75,3.75)}
def centers(k,h):
    """Mitten aller Fenster: dunkle Flecken der Bemalung, jede Stelle über alle Dreiecke zurück in den Raum (gestreckte Rümpfe nutzen Bildteile mehrfach)"""
    s=h['s'];im=np.asarray(Image.open(R+MT[k]+'.webp').convert('L')).astype(np.float32);H,W=im.shape;dt=np.asarray(Image.open(R+k+'_det.webp').convert('RGB').resize((W,H)))[...,0];bg=cv2.medianBlur(cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA).astype(np.uint8),31);bg=cv2.resize(bg,(W,H)).astype(np.float32)
    T=[];X3=[]
    for m in h['mesh']:
        if m['t']!=MT[k]+'.webp' or h['nodes'][m['n']]['a']:continue
        V,I=m['V'],m['I'];X=V['p'][:,:3]*s;u=m['u'];uv=np.column_stack([u[0]+V['t'][:,0]/65535*u[2],1-(u[1]+V['t'][:,1]/65535*u[3])])*[W,H];Q=X[I];f=(np.abs(Q[:,:,0]).max(1)>1)&(np.abs(Q[:,:,0]).max(1)<4);T.append(uv[I[f]]);X3.append(Q[f])
    T=np.concatenate(T);X3=np.concatenate(X3);d=(T[:,1,1]-T[:,2,1])*(T[:,0,0]-T[:,2,0])+(T[:,2,0]-T[:,1,0])*(T[:,0,1]-T[:,2,1]);ok=np.abs(d)>1e-6;T,X3,d=T[ok],X3[ok],d[ok]
    def loc(p):
        a=((T[:,1,1]-T[:,2,1])*(p[0]-T[:,2,0])+(T[:,2,0]-T[:,1,0])*(p[1]-T[:,2,1]))/d;b=((T[:,2,1]-T[:,0,1])*(p[0]-T[:,2,0])+(T[:,0,0]-T[:,2,0])*(p[1]-T[:,2,1]))/d;c=1-a-b;g=(a>=-.002)&(b>=-.002)&(c>=-.002);return a[g,None]*X3[g,0]+b[g,None]*X3[g,1]+c[g,None]*X3[g,2]
    dark=((im<bg-45)&(im<175))|(dt>90);lab,n=ndi.label(dark);O=[];px=[]
    for i,q in enumerate(ndi.find_objects(lab)):
        hh,ww=q[0].stop-q[0].start,q[1].stop-q[1].start
        if max(hh,ww)>W*.03 or max(hh,ww)<3:continue
        y0,y1,x0,x1=q[0].start,q[0].stop,q[1].start,q[1].stop;c=loc(((x0+x1)/2,(y0+y1)/2))
        if not len(c):continue
        E=[loc(p) for p in((x0+.3,(y0+y1)/2),(x1-.3,(y0+y1)/2),((x0+x1)/2,y0+.3),((x0+x1)/2,y1-.3))]
        for p in c:
            r=[p]+[e[np.linalg.norm(e-p,axis=1).argmin()] for e in E if len(e) and np.linalg.norm(e-p,axis=1).min()<.5];r=np.array(r);O.append([p[0],(r[:,1].min()+r[:,1].max())/2,(r[:,2].min()+r[:,2].max())/2,np.ptp(r[:,2]),np.ptp(r[:,1]),i+1])
    return np.array(O),lab,im,bg
def rows(k,h):
    O,lab,im,bg=centers(k,h);out={};ids=set()
    for r,y in enumerate([HY[k]]+([UP[k]] if k in UP else [])):
        for sd in(1,-1):
            q=O[(O[:,0]*sd>0)&(O[:,1]>y[0])&(O[:,1]<y[1])&(O[:,3]>.07)&(O[:,3]<.45)&(O[:,4]>.05)&(O[:,4]<.62)];q=q[np.argsort(q[:,2])];G=[]
            for p in q:# geteilte Fenster (halb gezogene Blende) zusammenfassen
                if G and p[2]-G[-1][-1][2]<.22:G[-1].append(p)
                else:G.append([p])
            L=[]
            for g in G:g=np.array(g);a=(g[:,1]-g[:,4]/2).min();b=(g[:,1]+g[:,4]/2).max();c=(g[:,2]-g[:,3]/2).min();e=(g[:,2]+g[:,3]/2).max();L.append([(c+e)/2,(a+b)/2,e-c,b-a,g])
            out[r,sd]=L
    return out,lab,im,bg
if __name__=='__main__':
    for k in sys.argv[1:] or MT:
        h=load(k);s=h['s'];W=[]
        if h.get('win'):print(k,'schon erledigt');continue
        if k=='b738':# echte Scheiben: zusammenhängende Teile des Scheibennetzes
            from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc
            m=next(m for m in h['mesh'] if m['g'] and len(m['I'])>2000);P=m['V']['p'][:,:3]*s;_,w=np.unique(m['V']['p'][:,:3],axis=0,return_inverse=True);w=w.reshape(-1);I=w[m['I']];n,l=cc(coo_matrix((np.ones(len(I)*2),(np.r_[I[:,0],I[:,1]],np.r_[I[:,1],I[:,2]])),(w.max()+1,)*2));l=l[w];C={}
            for sd in(1,-1):
                L=[]
                for c in range(n):
                    p=P[l==c];a,b=p.min(0),p.max(0)
                    if (a[0]+b[0])*sd>0 and .15<b[2]-a[2]<.45 and .2<b[1]-a[1]<.6:L.append([(a[2]+b[2])/2,(a[1]+b[1])/2,b[2]-a[2],b[1]-a[1]])
                C[0,sd]=sorted(L)
            rem=None
        else:C,lab,im,bg=rows(k,h);rem=set()
        ws=np.median([l[2:4] for L in C.values() for l in L],0)
        for (r,sd),L in C.items():
            a=np.array([l[:4] for l in L]);ym=np.median(a[:,1]);g=abs(a[:,1]-ym)<.09;Z=a[g];q=[]
            for j,p in enumerate(L):
                if g[j] and (not q or p[0]-q[-1][0]>.3):
                    q.append(p)
                if g[j] and rem is not None:rem|=set(p[4][:,5].astype(int))
            W.append([[round(float(p[0]),3),round(float(p[1]),3)] for p in q])
        z=np.concatenate([np.array(w)[:,0] for w in W]);d=np.concatenate([np.diff(np.array(w)[:,0]) for w in W]);pt=float(np.median(d[d<.75]));ph=float(np.angle(np.exp(2j*np.pi*z/pt).mean())/(2*np.pi)*pt)
        h['win']=dict(r=W,w=[round(float(v),3) for v in ws],p=round(pt,4),o=round(ph,3),ys=(HY[k][1]+UP[k][0])/2 if k in UP else 99);print(k,[len(w) for w in W],'Maß',ws.round(3),'Raster %.3f'%pt,'z',z.min(),z.max())
        if rem is not None:# gemalte Fenster samt Rand entfernen
            f=R+MT[k]+'.webp';a=np.asarray(Image.open(f).convert('RGB'));M=np.isin(lab,list(rem)).astype(np.uint8);q=max(3,round(a.shape[1]/4096*6));M=cv2.dilate(M,np.ones((2*q+1,)*2,np.uint8));o=cv2.inpaint(a[...,::-1].copy(),M,q,cv2.INPAINT_TELEA)[...,::-1];Image.fromarray(o).save(f,quality=88,method=5)
        save(k,h)
