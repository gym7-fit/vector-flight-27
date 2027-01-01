# Triebwerksstart als durchgehende Aufnahme: Anlasser, Zündung und Hochlauf überblendet, Pegel stufenlos geführt
import json,subprocess,numpy as np,os
O='/home/claude/raw/snd/';S='/home/claude/raw/snd_src/';os.makedirs(S,exist_ok=True);M=json.load(open(O+'index.json'));R=32000
SRC=dict(cs='cfm_x_sta',cr='cfm_x_run',is_='cfm_c_sta',ir='cfm_c_run',ge='ge_x_run',rr='rr_x_run',ap='apu_sta')
for n in SRC.values():
    if os.path.exists(O+n+'.mp3'):os.replace(O+n+'.mp3',S+n+'.mp3')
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
def env(n,pts):t=np.arange(n)/R;return 10**(np.interp(t,[p[0] for p in pts],[p[1] for p in pts])/20)
def out(n,a,br=64):
    p=np.abs(a).max();a=a*min(1,.93/p);x=S+'t.wav';raw=(a*32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(R),'-ac','1','-i','-','-c:a','libmp3lame','-b:a',f'{br}k',O+n+'.mp3'],input=raw,check=True);M[n]=round(len(a)/R,3);print(n,M[n],os.path.getsize(O+n+'.mp3')//1024,'KB')
rng=np.random.default_rng(3)
def light(n,t0,g):                                                            # dumpfer Druckanstieg beim Zünden
    t=np.arange(n)/R-t0;e=np.where(t>0,(1-np.exp(-np.maximum(t,0)/.5))*np.exp(-np.maximum(t,0)/4),0);z=lp(rng.standard_normal(n),75);return z/z.std()*e*g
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
out('leap_x_go',start('cfm_x_sta','cfm_x_run',34,27,-27,-16,rs=.84,rr=.8,lg=.06));out('leap_c_go',start('cfm_c_sta','cfm_c_run',34,27,-33,-23,rs=.84,rr=.8,lg=.03,sl=(0,6)))
out('rr_x_go',start('cfm_x_sta','cfm_x_run',24,34,-24,-14,rs=.72,rr=.66,lg=.08))
def one(T,tail,rate,lo,hi,t0,lg):
    a=rd('ge_x_run',rate=rate);a=a[int(.9*R):];w=len(a)/R;a=rd('ge_x_run',tempo=w/(T+.9),rate=rate)[int(.9*R):];a=flat(a,.35);a=fit(a,T+tail,max(0,len(a)/R-6.5),5.2);n=len(a)
    return a*env(n,[(0,lo-14),(1.5,lo),(t0,lo+(hi-lo)*.55),(T*.8,hi-.5),(T,hi),(T+1,hi),(n/R,hi-46)])+light(n,t0+.4,lg)
out('ge_x_go',one(41,9,1,-25,-14,15,.06));out('gx_x_go',one(46,9,.86,-27,-15,18,.05))
# Hilfsturbine: 45 s ohne Tonhöhenfehler, läuft in den Dauerton über
a=rd('apu_sta',tempo=60.7/45.5);a=flat(a,.55);a=fit(a,50,30,10);out('apu_sta',a*env(len(a),[(0,-34),(1,-22),(30,-20),(45,-20),(50,-60)]),48)
for n in ('cfm_x_sta','cfm_x_run','cfm_c_sta','cfm_c_run','ge_x_run','rr_x_run'):M.pop(n,None)
json.dump(M,open(O+'index.json','w'),separators=(',',':'))
