# Sharklets der A320-Familie aufrichten: Blatt über dem Übergangsbogen gerade, WIN Grad aus der Senkrechten; Spitze (Spannweite) und Höhe bleiben.
# x' = |x| + m(x)*f(h), h = Höhe über dem Flügelende (Blatthöhe H); f = (H-h)*(tan(Neigung alt)-tan(WIN))*S(h/(.17*H)), S = 3t²-2t³ begrenzt auf 0..1: über dem Bogen (unten 0,39 m, darunter beginnt keine lange Blattfläche) linear, das Blatt bleibt eben; m blendet von 1,35 bis 1,0 m vor der Spitze ein
# Wirkt auf raw/air/<typ>.bin, mehrfach aufrufbar (ein schon steiles Blatt bleibt). Nach jedem Lauf von neo.py / export.py a320 neu aufrufen, dann pack.py
import sys,json,struct,math,numpy as np
WIN=6.5;R='/home/claude/raw/air/'
for k in sys.argv[1:] or ['a320','a20n','a21n']:
    b=open(R+k+'.bin','rb').read();hl=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+hl]);B=bytearray(b[4+hl:]);s=h['s'];D=np.dtype([('p','<i2',4),('n','i1',4),('c','u1',4),('t','<u2',2)])
    M=[np.frombuffer(B,D,m['v'],m['o']) for m in h['mesh']]
    def pts():# Netzkanten dicht abtasten, nur rechts
        o=[]
        for m,V in zip(h['mesh'],M):
            P=V['p'][:,:3]*s
            if P[:,0].max()<16.4:continue
            I=np.frombuffer(B,'<u4' if m['v']>65535 else '<u2',m['i'],m['io']).reshape(-1,3);I=I[P[I][:,:,0].min(1)>16]
            for t in np.linspace(0,1,12):
                for e in range(3):o.append(P[I[:,e]]*(1-t)+P[I[:,(e+1)%3]]*t)
        return np.concatenate(o)
    def mid(q):
        xc=[]
        for c in hs:
            w=q[(np.abs(q[:,1]-yb-c)<.05)&(q[:,0]>xt-1.6),0];xc.append((w.min()+w.max())/2 if len(w)>3 else np.nan)
        xc=np.array(xc);g=~np.isnan(xc);return np.interp(hs,hs[g],xc[g])
    ang=lambda xc:math.degrees(math.atan(np.polyfit(hs[u],xc[u],1)[0]))
    q=pts();xt=q[:,0].max();yb=np.median(q[q[:,0]<16.3,1]);H=q[:,1].max()-yb;hs=np.linspace(.06,1,40)*H;u=(hs>H*.45)&(hs<H*.97);xc=mid(q);a0=ang(xc)
    if a0<WIN+1.5:print(k,'schon steil: %.1f°'%a0);continue
    hs=np.linspace(0,H,120);t=np.clip(hs/(H*.17),0,1);F=(H-hs)*(math.tan(math.radians(a0))-math.tan(math.radians(WIN)))*t*t*(3-2*t);X=hs
    for V in M:
        P=V['p'][:,:3]*s;ax=np.abs(P[:,0]);d=P[:,1]-yb;w=np.clip((ax-(xt-1.35))/.35,0,1)*(d>0)*(P[:,2]<9)
        if not w.any():continue
        V=V;sg=np.sign(P[:,0]);V['p'][:,0]=np.round((P[:,0]+sg*w*np.interp(d,X,F))/s)
        df=(np.interp(d+.03,X,F)-np.interp(d-.03,X,F))/.06*w;n=V['n'][:,:3]/127.;n=np.column_stack([n[:,0],n[:,1]-sg*df*n[:,0],n[:,2]]);n/=np.maximum(np.linalg.norm(n,axis=1),1e-6)[:,None];g=w>0;V['n'][:,:3][g]=np.round(n[g]*127)
    q=pts();print(k,'Höhe %.2f Neigung %.1f -> %.1f° halbe Spannweite %.2f -> %.2f'%(H,a0,(hs:=np.linspace(.06,1,40)*H,ang(mid(q)))[1],xt,q[:,0].max()),'größte Verschiebung %.2f'%F.max())
    open(R+k+'.bin','wb').write(b[:4+hl]+bytes(B))
