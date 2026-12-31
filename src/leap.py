# LEAP-1B-Klang aus echten Triebwerksaufnahmen (CFM56-5B, GPL 2, A320-family), umgestimmt auf die LEAP-Drehzahlen:
# 100 % N1 = 4397/min (EASA E.115), 18 Fanschaufeln. Aufnahme: 36 Schaufeln, 100 % = 5000/min.
# Heulton der Aufnahme 1421 Hz bei 47 % N1 -> LEAP 620 Hz; Kreissäge mit 80 Hz Wellenabstand (96 %) -> 70,4 Hz
import numpy as np,subprocess,json,glob,os
from scipy.ndimage import median_filter
from scipy.signal import resample_poly
from fractions import Fraction
R='/home/claude/raw/snd/';A='/home/claude/legoboyvdlp/a320-family/Sounds/';SR=32000
def rd(p):
    f=[x for x in glob.glob(A+'**/*.wav',recursive=True) if x.endswith('/'+p)][0];return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).copy()
W=4096;Hp=W//4;win=np.hanning(W)
def stft(x):x=np.pad(x,(W,W));return np.array([np.fft.rfft(x[i:i+W]*win) for i in range(0,len(x)-W,Hp)]).T
def ist(S,n):
    o=np.zeros(S.shape[1]*Hp+W*2);w=np.zeros_like(o)
    for i in range(S.shape[1]):o[i*Hp:i*Hp+W]+=np.fft.irfft(S[:,i])*win;w[i*Hp:i*Hp+W]+=win**2
    return (o/np.maximum(w,1e-3))[W:W+n]
def split(x):# Töne und Rauschen trennen
    S=stft(x);M=np.abs(S);h=median_filter(M,(1,23));p=median_filter(M,(31,1));k=1/(1+(p*1.55/np.maximum(h,1e-9))**4);return ist(S*k,len(x)),ist(S*(1-k),len(x))
def rate(x,r):# r<1 tiefer
    f=Fraction(1/r).limit_denominator(200);return resample_poly(x,f.numerator,f.denominator)
def eq(x,P):# P: Stützstellen (Hz, dB)
    F=np.fft.rfftfreq(len(x),1/SR);g=np.interp(np.log(np.maximum(F,10)),np.log([p[0] for p in P]),[p[1] for p in P]);return np.fft.irfft(np.fft.rfft(x)*10**(g/20),len(x))
def peak(x,f0,db,q=.03):F=np.fft.rfftfreq(len(x),1/SR);return np.fft.irfft(np.fft.rfft(x)*10**(db*np.exp(-(np.log(np.maximum(F,1)/f0)/q)**2)/20),len(x))
u=lambda x:x/x.std()
J=json.load(open(R+'index.json'));RM={}
def out(n,x,mx=9,rms=.13,st=.4):
    x=x[int(st*SR):];L=min(len(x)-10,int(mx*SR));F=int(min(1.2*SR,L*.28));x=x[:L];t=np.linspace(0,1,F);y=x[:L-F].copy();y[:F]=x[:F]*np.sqrt(t)+x[L-F:]*np.sqrt(1-t);y-=y.mean();y*=rms/y.std();y=np.tanh(y*1.02);RM[n]=y
    p=int(.12*SR);z=np.concatenate([y[-p:],y,y[:p]]).astype(np.float32);subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-c:a','libmp3lame','-b:a','88k',R+n+'.mp3'],input=z.tobytes(),check=True);J[n]=round(len(y)/SR,5)
def al(a,b):n=min(len(a),len(b));return a[:n],b[:n]
def mix(*q):n=min(len(a) for a,_ in q);return sum(u(a[:n])*g for a,g in q)
if __name__=='__main__':
    for f in glob.glob(R+'b38m_*'):os.remove(f);J.pop(os.path.basename(f)[:-4],None)
    wh=620/1421;bz=.88
    for k,d in(('x','external'),('c','cockpit'),('w','wingaft')):
        ex=k=='x'
        lo=rd(f'{d}/cfm-'+('idleClose' if ex else 'idle')+'.wav');sp=rd(f'{d}/cfm-'+('spoolClose' if ex else 'lowspool')+'.wav');bu=rd(f'{d}/cfm-buzz.wav');ru=rd(f'{d}/cfm-'+('rumble' if ex else 'comb-full')+'.wav')
        if ex:sp=sp[3*SR:17*SR]
        T,N=split(sp);out(f'b38m_{k}_wh',eq(mix((rate(T,wh),1),(rate(N,wh),.42),(N,.16)),[(60,-14),(180,-4),(500,0),(1500,0),(4000,-7),(12000,-16)]))
        T,N=split(bu);b=mix((rate(T,bz),1),(rate(N,bz),.5));f1=18*70.4
        b=peak(peak(b,f1,7),2*f1,-9);out(f'b38m_{k}_bz',eq(b,[(40,-8),(120,0),(600,2),(1500,0),(2600,-5),(9000,-13)]),st=.05)
        # Röhren: tiefe Wellenordnungen der echten Aufnahme, angeraut und langsam schwebend
        B=rate(bu,bz);g=eq(B,[(35,-30),(60,-2),(90,2),(260,3),(460,4),(760,0),(1150,-9),(1900,-24)]);g=u(g);n=len(g);t_=np.arange(n)/SR;g=np.tanh(g*1.9)*(1+.28*np.sin(2*np.pi*5.86*t_)*np.sin(2*np.pi*.7*t_+1));R0=u(eq(ru,[(40,-8),(110,1),(500,3),(1000,-8),(3000,-26)]));g=mix((g,1),(np.tile(R0,int(np.ceil(n/len(R0))))[:n],.55));out(f'b38m_{k}_gr',eq(g,[(40,-6),(100,0),(700,0),(1500,-8),(6000,-24)]),st=.05)
        out(f'b38m_{k}_lo',eq(rate(lo,.93),[(40,-5),(150,0),(1200,-1),(5000,-6),(14000,-13)]))
        out(f'b38m_{k}_ru',eq(ru,[(40,1),(200,1),(900,-1),(3000,-5),(12000,-11)]))
    json.dump(J,open(R+'index.json','w'),separators=(',',':'));print({n:J[n] for n in J if 'b38m' in n})
