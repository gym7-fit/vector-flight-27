import numpy as np,wave,subprocess,os,json,sys
H='/home/claude/';A=H+'legoboyvdlp/a320-family/Sounds/';C=H+'c172p-team/c172p/Sounds/';B=H+'FGMEMBERS/737-800YV/Sounds/';E=H+'FGMEMBERS/A380-omega/Sounds/';O=H+'sim/snd/';os.makedirs(O,exist_ok=True)
import glob
def fnd(root,rel):
    q=[f for f in glob.glob(root+'**/*.wav',recursive=True) if f.endswith('/'+rel)];assert q,(root,rel);return q[0]
def rd(f,sr):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True);return np.frombuffer(r.stdout,np.float32).copy()
M={};import shutil;shutil.rmtree(O);os.makedirs(O);D=H+'legoboyvdlp/IDG-A33X/Sounds/FL2070/';B7=B+'FL2070/'
def out(n,x,sr,br,loop=0):
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac','1','-i','-','-c:a','libmp3lame','-b:a',f'{br}k',O+n+'.mp3'],input=x.astype(np.float32).tobytes(),check=True);M[n]=loop
def loop(n,f,mx=6,sr=32000,br=80,st=0,rms=.13):
    x=rd(f,sr);x=x[int(st*sr):]
    # Ränder ohne Stille, dann nahtlose Überblendung
    e=np.convolve(np.abs(x),np.ones(800)/800,'same');ok=np.where(e>e.max()*.12)[0];x=x[ok[0]:ok[-1]]
    L=min(len(x),int(mx*sr));F=int(min(.6*sr,L*.25));x=x[:L];t=np.linspace(0,1,F);y=x[:L-F].copy();y[:F]=x[:F]*np.sqrt(t)+x[L-F:]*np.sqrt(1-t)
    y-=y.mean();y*=rms/np.sqrt((y**2).mean());y=np.tanh(y*1.0)
    p=int(.12*sr);z=np.concatenate([y[-p:],y,y[:p]]);out(n,z,sr,br,round(len(y)/sr,5))
def one(n,f,mx=9,sr=32000,br=64,pk=.8,st=0):
    x=rd(f,sr)[int(st*sr):int((st+mx)*sr)];x=x*pk/max(np.abs(x).max(),1e-6);k=min(1500,len(x)//4);x[-k:]*=np.linspace(1,0,k);out(n,x,sr,br)

# je Triebwerk eigene Aufnahmen: Cockpit (c), Kabine hinten (w), außen (x)
for n,q in(('idle','idleClose'),('idleR','idleRear'),('buzz','buzz'),('rum','rumble'),('far','rumbleDist'),('rev','reverse')):loop('a320_x_'+n,fnd(A,f'external/cfm-{q}.wav'),8 if n in('rum','far') else 6)
loop('a320_x_spool',fnd(A,'external/cfm-spoolClose.wav'),8,st=3)
for n,q in(('idle','idle'),('low','lowspool'),('hum','hum'),('comb','comb-full'),('buzz','buzz'),('rev','reverse')):loop('a320_c_'+n,fnd(A,f'cockpit/cfm-{q}.wav'),8);loop('a320_w_'+n,fnd(A,f'wingaft/cfm-{q}.wav'),8,sr=24000 if q!='reverse' else 32000)
for k,e,X in(('b738','cfm',B7),('b744','ge',D),('a388','rr',D)):
    for i,n in((1,'lo'),(2,'mid'),(3,'hi')):loop(f'{k}_c_{n}',X+f'{e}1{i}a.wav',9);loop(f'{k}_x_{n}',X+f'xabn1{i}.wav',9)
for k,X in(('b738',B7),('gross',D)):
    for i,n in((1,'lo'),(2,'mid'),(3,'hi')):loop(f'{k}_w_{n}',X+f'axx2{i}.wav',9)
for n,q in(('rum','rumble'),('far','rumbleDist'),('rev','reverse'),('buzz','buzz')):loop('gross_x_'+n,fnd(A,f'external/v2500-{q}.wav'),8)
for n in(1,2,4):one(f'donner{n}',fnd(A,f'Effects/thunder{n}.wav'),9,24000,56)
loop('regen',fnd(A,'Effects/rain.wav'),7);loop('regen_c',fnd(A,'Effects/rain-windshield.wav'),4.5)
loop('trent',E+'a380-trent_04_loop_mono.wav',2)
loop('c_eng',C+'engine.wav',9,br=112);loop('c_idle',C+'engine-idle.wav',9,br=112);one('c_start',C+'engine-start.wav');loop('c_stall',C+'stall2.wav',3);loop('c_roll',C+'tires-rolling-asphalt.wav',6);loop('grass',C+'tires-rolling-gravel.wav',5);loop('c_flap',C+'flaps-motor.wav',5)
loop('wind_p',fnd(A,'SASA/wind_cockpit.wav'),3,sr=24000);loop('wind_c',fnd(A,'SASA/wind_cabin.wav'),8);loop('air',fnd(A,'SASA/A320_aircond.wav'),4);loop('roll_c',fnd(A,'SASA/Cockpit_Roll.wav'),4,sr=24000);loop('roll_x',fnd(A,'SASA/Roll.wav'),7)
one('touch',fnd(A,'SASA/Touch-Main.wav'));one('screech',C+'tires-screech-asphalt.wav',1.4);one('gear',fnd(A,'SASA/A320_gear.wav'),12.5,24000);loop('flap',fnd(A,'SASA/A320_flapmotor.wav'),5,sr=24000);one('crash',C+'crash.wav');one('click',C+'flaps-click.wav');
one('apoff',fnd(A,'Cockpit/cavalry-charge-once.wav'));one('crc',fnd(A,'Cockpit/crc.wav'));loop('cricket',fnd(A,'Cockpit/cricket.wav'),.6);one('stallv',fnd(A,'Cockpit/stall_voice.wav'));one('kapoff',C+'kap140-disengage.wav');one('b_apoff',B+'Apdisco.wav');loop('shaker',H+'FGMEMBERS/747-400/Sounds/shaker.wav',1.4,sr=24000)
for n in('1000','500','100','50','40','30','20','10','retard'):one('a_'+n,fnd(A,f'GPWS/{n}.wav'),sr=24000,br=48)
for n in('1000','500','100','50','40','30','20','10'):one('b_'+n,B+f'gpws/altitude-{n}.wav',sr=24000,br=48)
for n in('pull-up','terrain','sink-rate','bank-angle','too-low-gear','too-low-flaps','glideslope'):one('g_'+n,B+f'gpws/{n}.wav',sr=24000,br=48)
json.dump(M,open(O+'index.json','w'),separators=(',',':'));print(len(M),sum(os.path.getsize(O+n+'.mp3') for n in M)//1024,'KB');print({n:v for n,v in M.items() if v})
