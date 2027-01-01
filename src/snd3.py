# Triebwerksstart als durchgehende Aufnahme: Anlasser, Zündung und Hochlauf überblendet, Pegel stufenlos geführt
import json,subprocess,numpy as np,os
O='/home/claude/raw/snd/';S='/home/claude/raw/snd_src/';os.makedirs(S,exist_ok=True);M=json.load(open(O+'index.json'));R=32000
SRC=dict(cs='cfm_x_sta',cr='cfm_x_run',is_='cfm_c_sta',ir='cfm_c_run',ge='ge_x_run',rr='rr_x_run',ap='apu_sta')
import shutil
for n in SRC.values():
    if n!='apu_sta' and os.path.exists(O+n+'.mp3'):os.replace(O+n+'.mp3',S+n+'.mp3')
for n in('apu_off','cfm_x_off','cfm_c_off'):                                 # unbearbeitete Auslaufaufnahmen einmalig sichern
    if not os.path.exists(S+n+'.mp3'):shutil.copy(O+n+'.mp3',S+n+'.mp3')
def rd(n,tempo=1,rate=1):
    f=[];t=tempo
    if rate!=1:f.append(f'asetrate={int(R*rate)},aresample={R}')
    while t<.5:f.append('atempo=.5');t/=.5
    if abs(t-1)>.005:f.append(f'atempo={t:.4f}')
    r=subprocess.run(['ffmpeg','-v','error','-i',S+n+'.mp3','-ac','1','-ar',str(R)]+(['-af',f'aresample={R},'+','.join(f)] if f else [])+['-f','f32le','-'],capture_output=True);return np.frombuffer(r.stdout,'f4').astype('f8')
def rms(a,w=1.2):
    n=int(R*w);c=np.cumsum(np.r_[0,a**2]);i=np.arange(len(a));lo=np.maximum(0,i-n//2);hi=np.minimum(len(a),i+n//2);return np.sqrt((c[hi]-c[lo])/(hi-lo))+1e-6
def flat(a,keep=.25):r=rms(a);m=np.median(r);return a*(m/r)**(1-keep)/m      # Pegelsprünge glätten, etwas Leben behalten
def steady(a,sec,st,ln):                                                      # gleichmäßigen Abschnitt nahtlos verlängern
    i=int(st*R);L=int(ln*R);x=int(1.0*R);seg=a[i:i+L];o=seg.copy();f=np.linspace(0,1,x)
    while len(o)<sec*R:o=np.r_[o[:-x],o[-x:]*np.sqrt(1-f)+seg[:x]*np.sqrt(f),seg[x:]]
    return o[:int(sec*R)]
def fit(a,sec,st,ln):return a[:int(sec*R)] if len(a)>=sec*R else np.r_[a[:-R],xf(a[-R:],steady(a,sec-len(a)/R+1,st,ln),1)]
def xf(a,b,s):
    n=int(s*R);f=np.linspace(0,1,n);return np.r_[a[:-n],a[-n:]*np.cos(f*np.pi/2)+b[:n]*np.sin(f*np.pi/2),b[n:]]
def lp(a,fc):
    F=np.fft.rfft(a);f=np.fft.rfftfreq(len(a),1/R);return np.fft.irfft(F/np.sqrt(1+(f/fc)**4),len(a))
def bp(a,lo,hi):
    F=np.fft.rfft(a);f=np.fft.rfftfreq(len(a),1/R);return np.fft.irfft(F/np.sqrt(1+(f/hi)**6)/np.sqrt(1+(lo/np.maximum(f,.1))**6),len(a))
def env(n,pts):t=np.arange(n)/R;return 10**(np.interp(t,[p[0] for p in pts],[p[1] for p in pts])/20)
def out(n,a,br=64):
    p=np.abs(a).max();a=a*min(1,.93/p);x=S+'t.wav';raw=(a*32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(R),'-ac','1','-i','-','-c:a','libmp3lame','-b:a',f'{br}k',O+n+'.mp3'],input=raw,check=True);M[n]=round(len(a)/R,3);print(n,M[n],os.path.getsize(O+n+'.mp3')//1024,'KB')
rng=np.random.default_rng(3)
def light(n,t0,g):                                                            # dumpfer Druckanstieg beim Zünden
    t=np.arange(n)/R-t0;e=np.where(t>0,(1-np.exp(-np.maximum(t,0)/1.1))*np.exp(-np.maximum(t,0)/5),0);z=bp(rng.standard_normal(n),38,95);return z/z.std()*e*g
def start(sta,run,T0,T1,lo,hi,rs=1,rr=1,tail=9,lg=.05,sl=(14,8)):
    a=rd(sta,rate=rs);b=rd(run,rate=rr);X=4.5
    a=fit(flat(a),T0+X/2,max(0,len(a)/R-sl[1]-1.2),sl[1]);w=(len(b)/R-2.2)
    b=b[:int(w*R)];want=T1+tail+X/2
    if w>want*1.25 or w<want*.8:
        b=rd(run,tempo=w/want if .6<w/want<1.7 else 1,rate=rr);b=b[:int((len(b)/R-2.2)*R)]
    b=fit(flat(b),want,max(0,len(b)/R-9.5),8);y=xf(a,b,X);y=flat(y,.5);n=len(y);y=y*env(n,[(0,lo-16),(1.5,lo),(T0*.6,lo+(hi-lo)*.35),(T0,lo+(hi-lo)*.6),(T0+T1*.5,hi-.5),(T0+T1,hi),(T0+T1+1,hi),(n/R,hi-46)])
    return y+light(n,T0+.4,lg)
# außen: laut am Triebwerk; im Cockpit deutlich leiser, aber ohne Sprung
out('cfm_x_go',start('cfm_x_sta','cfm_x_run',18,24,-25,-15));out('cfm_c_go',start('cfm_c_sta','cfm_c_run',18,24,-31,-22,lg=.03,sl=(0,6)))
# LEAP: tiefes Stöhnen und Brummen. Quelle sind die eigenen LEAP-Aufnahmen (Sägezahn-/Rumpelschicht), langsamer abgespielt, zwei
# leicht verstimmte Wellen (Schwebung), dazu sanfte Sättigung: Obertöne bei 80-250 Hz, damit es auch auf kleinen Lautsprechern trägt
def raw(n):r=subprocess.run(['ffmpeg','-v','error','-i',O+n+'.mp3','-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True);return np.frombuffer(r.stdout,'f4').astype('f8')
def ring(n):a=raw(n);i=int(.08*R);return a[i:i+int(round(M[n]*R))]                # nahtlose Schleife ohne Rand
def vari(a,rate):p=np.cumsum(rate)%len(a);i=p.astype(int);f=p-i;return a[i]*(1-f)+a[(i+1)%len(a)]*f
GR,RU=ring('b38m_x_gr'),ring('b38m_x_ru')
def nrm(a):return a/a.std()
def groan(rate,wob):                                                          # rate: Verlauf der Abspielgeschwindigkeit je Abtastwert, wob: Schwellen 0..1
    g=vari(GR,rate)+.85*vari(GR,rate*1.0085+2e-9)*wob+.5*vari(GR,rate*1.5);g=bp(nrm(g),45,330);g=np.tanh(nrm(g)*1.15);return nrm(bp(g,62,520))
def slow(n,fc,s):z=bp(np.random.default_rng(s).standard_normal(n),.02,fc);return z/z.std()
def moan(f,n,s=5):                                                            # Ton der Kernwelle (1/Umdrehung, bei 100 % N2 rund 336 Hz) mit halber und doppelter Ordnung, Schwebung und Lebendigkeit
    f=f*(1+.0022*slow(n,2.5,s));p=2*np.pi*np.cumsum(f)/R;q=2*np.pi*np.cumsum(f*1.006)/R;hv=np.clip(1.25-f/260,.35,1);am=lambda i:np.clip(1+.28*slow(n,3.5,s+i),.25,2)
    return nrm(np.sin(p)*am(1)+.7*np.sin(q+1)*am(2)+.5*np.sin(p/2+.4)*am(3)+.62*np.sin(2*p+.9)*am(4)*hv+.25*np.sin(1.5*p+2)*am(5)+.34*np.sin(3*p)*am(6)*hv)
def leapgo(inn):
    T0,T1=34,27;y=start('cfm_c_sta' if inn else 'cfm_x_sta','cfm_c_run' if inn else 'cfm_x_run',T0,T1,-33 if inn else -27,-23 if inn else -16,rs=.84,rr=.8,lg=.03 if inn else .05,sl=(0,6) if inn else (14,8));n=len(y);t=np.arange(n)/R
    k=np.interp(t,[0,6,20,34,48,61,70],[.3,.34,.46,.5,.58,.62,.62]);w=.5+.5*np.sin(2*np.pi*(.42*t+.6*np.sin(t*.31)))                      # Tonhöhe folgt der Welle
    g=groan(k,.35+.65*w)*(.62+.38*w);ru=nrm(bp(vari(RU,np.interp(t,[0,34,61,70],[.42,.5,.66,.66])),40,210))
    a=env(n,[(0,-60),(3,-46),(9,-31),(20,-23.5),(34,-21.5),(40,-18.5),(50,-18.5),(61,-20.5),(62,-20.5),(70,-62)]);b=env(n,[(0,-60),(4,-44),(20,-32),(34,-29),(37,-21),(44,-20),(61,-23),(62,-23),(70,-62)])
    if inn:a*=.50;b*=.62;g=bp(g,40,260)
    # Drehzahlverlauf wie im Simulator (sys.js): N2 und Ton laufen zusammen
    q=np.clip(t/T0,0,1);z=np.clip((t-T0)/T1,0,1);x=np.maximum(.4*(1-(1-q)**1.7),.4+.6*z*z*(3-2*z))*(t<T0+40);x=np.where(t<T0,.4*(1-(1-q)**1.7),.4+.6*z*z*(3-2*z));f=336*.67*x
    m=moan(np.maximum(f,8),n)*env(n,[(0,-70),(7,-50),(12,-32),(19,-23),(27,-20),(34,-21),(41,-20),(50,-21.5),(61,-25),(62,-25),(70,-66)])*(.6 if inn else 1)
    if not inn:y=y*env(n,[(0,0),(36,0),(54,-6),(70,-7)])                     # Höhen enden auf dem Pegel der Leerlaufschleifen
    y=y+g*a*.72+ru*b+m;return np.tanh(y/.8)*.8
out('leap_x_go',leapgo(0));out('leap_c_go',leapgo(1))
# Leerlauf-Stöhnen als nahtlose Schleife (Tonhöhe im Simulator mit N1 geführt)
def gloop(sec):
    n=int(sec*R);t=np.arange(n)/R;r0=round(sec*R*.62/len(GR))*len(GR)/n;r2=(round(sec*R*.62/len(GR))+0)*len(GR)/n
    w=.5+.5*np.sin(2*np.pi*3/sec*t+.8*np.sin(2*np.pi*2/sec*t));dr=.0085*np.cos(2*np.pi*t/sec)*r0;y=groan_l(r0,r2+dr,w);ru=vari(RU,np.full(n,round(sec*R*.66/len(RU))*len(RU)/n))
    y=y*(.66+.34*w);y=nrm(y)+.62*nrm(sum(c*np.sin(2*np.pi*f*t+p)*(1+.25*np.sin(2*np.pi*k*t/sec+p)) for f,c,p,k in((225,1,0,5),(226.125,.7,1,3),(112.5,.75,2,7),(113.125,.5,.5,4),(337.5,.22,3,6),(450,.25,1.5,5))));P=lambda a,lo,hi:bp(np.tile(a,3),lo,hi)[n:2*n];y=nrm(P(y,55,520))+.55*nrm(P(ru,40,210));y=y/y.std()*.123;return np.r_[y,y[:int(.3*R)]]
def groan_l(r0,rb,w):
    n=len(w);g=vari(GR,np.full(n,r0))+.85*vari(GR,rb)*w;h=vari(GR,np.full(n,round(n*r0*1.5/len(GR))*len(GR)/n));return np.tanh(nrm(g+.5*h)*1.15)
y=gloop(8);out('b38m_x_gn',y,56);M['b38m_x_gn']=8.0
out('rr_x_go',start('cfm_x_sta','cfm_x_run',24,34,-24,-14,rs=.72,rr=.66,lg=.08))
def one(T,tail,rate,lo,hi,t0,lg):
    a=rd('ge_x_run',rate=rate);a=a[int(.9*R):];w=len(a)/R;a=rd('ge_x_run',tempo=w/(T+.9),rate=rate)[int(.9*R):];a=flat(a,.35);a=fit(a,T+tail,max(0,len(a)/R-6.5),5.2);n=len(a)
    return a*env(n,[(0,lo-14),(1.5,lo),(t0,lo+(hi-lo)*.55),(T*.8,hi-.5),(T,hi),(T+1,hi),(n/R,hi-46)])+light(n,t0+.4,lg)
out('ge_x_go',one(41,9,1,-25,-14,15,.06));out('gx_x_go',one(46,9,.86,-27,-15,18,.05))
# Hilfsturbine: 45 s ohne Tonhöhenfehler, läuft in den Dauerton über
a=rd('apu_sta',tempo=60.7/45.5);a=flat(a,.55);a=fit(a,50,30,10);out('apu_sta',a*env(len(a),[(0,-34),(1,-22),(30,-20),(45,-20),(50,-60)]),48)
# Auslauf: Aufnahme bleibt am Original, Pegel fällt von Anfang an mit der Drehzahl und verklingt sanft
def fade(n,pts,br,T,cut=None):
    a=rd(n);a=flat(a,.15);a=np.pad(a,(0,max(0,int(T*R)-len(a))))[:int(T*R)];t=np.arange(len(a))/R
    if cut:lo=bp(a,20,700);q=np.interp(t,*cut);a=a*(1-q)+lo*q                 # Höhen verschwinden zuerst
    out(n,a*env(len(a),pts),br)
fade('apu_off',[(0,-60),(.05,-24),(1.5,-25),(4,-30),(8,-38),(12,-47),(16,-62)],48,16,([0,3,11],[0,.1,1]))
for n in('cfm_x_off','cfm_c_off'):fade(n,[(0,-60),(.08,-18),(3,-21),(8,-26),(16,-33),(28,-43),(40,-60)],48,40,([0,6,24],[0,.1,1]))
for n in ('cfm_x_sta','cfm_x_run','cfm_c_sta','cfm_c_run','ge_x_run','rr_x_run'):M.pop(n,None)
json.dump(M,open(O+'index.json','w'),separators=(',',':'))
