# Weitere Aufnahmen: GEnx, Anlassen/Abstellen je Triebwerk, APU, Klimaanlage, Avionik (alles GPL, siehe Quellen)
import re,json,os
s=open('/home/claude/conv/snd.py').read()
i=s.index('M={}');j=s.index('def out(')
exec(s[:i]);O='/home/claude/raw/snd/';M=json.load(open(O+'index.json'));exec(s[j:s.index('# je Triebwerk')])
S7=H+'b787/IskenderWang_787-family/Sounds/';SA=A+'SASA/';CF=SA+'CFM56B/';MX=H+'max/sriemmanuel787_737-MAX/Sounds/'
loop('b789_x_wh',S7+'whine.wav',7.5);loop('b789_x_tu',S7+'turbine.wav',9);loop('b789_c_wh',S7+'whine-inside.wav',9);loop('b789_x_jet',S7+'jet.wav',6.5,st=.3)
def full(n,f,mx=60,sr=32000,br=72,pk=.85):one(n,f,mx,sr,br,pk)
# CFM56: Anlasser und Hochlauf, außen und im Cockpit
full('cfm_x_sta',CF+'external/cfm-starter.wav');full('cfm_x_run',CF+'external/cfm-startup.wav');full('cfm_x_off',CF+'external/cfm-shutdown.wav')
full('cfm_c_sta',CF+'start/A320_cockpit_starter.wav',sr=22050,br=56);full('cfm_c_run',CF+'start/A320_cockpit_startup.wav',sr=22050,br=56);full('cfm_c_off',CF+'start/A320_cockpit_shutdown.wav',sr=22050,br=56)
full('ge_x_run',H+'FGMEMBERS/747-400/Sounds/engine-start.wav');full('rr_x_run',H+'FGMEMBERS/A380-omega/Sounds/trent_starter02_mono.wav')
full('apu_sta',S7+'apu_strt.wav',62,22050,56);full('apu_off',S7+'apu_stop.wav',22,22050,56);loop('apu_run',S7+'apu_run.wav',12,22050,56);loop('apu_nb',SA+'x320_apu.wav',3.3,32000,72)
loop('sys_av',MX+'avionics.wav',12,32000,64);loop('sys_pack',SA+'Pack-In.wav',2,32000,64);loop('sys_ptu',A+'Hydraulic/airbus_ptu.wav',3.1,24000,56);loop('sys_hyd',A+'Hydraulic/yellowHydPump.wav',2.2,24000,56)
for n,f in(('sys_bat','Cockpit/relay-battery.wav'),('sys_ext','Cockpit/relay-external.wav'),('sys_apu','Cockpit/relay-apu.wav'),('sys_sw','Cockpit/switch.wav'),('sys_chime','Cockpit/cabin-chime.wav')):one(n,A+f,3,32000,72)
json.dump(M,open(O+'index.json','w'),separators=(',',':'))
import glob
for f in sorted(glob.glob(O+'*')):
    if re.match('cfm|ge_|rr_|apu|sys|b789',os.path.basename(f)):print(os.path.basename(f),os.path.getsize(f)//1024,end=' | ')
