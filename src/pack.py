# Pakete schreiben: [u32 Kopflänge][JSON-Kopf][Nutzdaten], als Ganzes mit zlib gepackt
import hashlib,base64,struct,json,os,glob,zlib,re
S_=os.environ.get('SIM','/home/claude/sim');R='/home/claude/raw/';D=S_+'/data/';size={}
import binascii
# Nutzdaten stecken verlustfrei in einem eigenen Block einer 1x1-PNG-Datei: wird überall unverändert als Binärdatei ausgeliefert
def png(z):
    ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',binascii.crc32(t+d)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',1,1,8,0,0,0,0))+ch(b'vfDt',z)+ch(b'IDAT',zlib.compress(b'\0\0'))+ch(b'IEND',b'')
def put(name,head,blob,files,key):
    tab={};o=len(blob);out=[blob]
    for n,p in files:
        b=open(p,'rb').read();pad=-o%4;out.append(b'\0'*pad);o+=pad;tab[n]=[o,len(b)];out.append(b);o+=len(b)
    head=dict(head);head[key]=tab;h=json.dumps(head,separators=(',',':')).encode();h+=b' '*(-(len(h)+4)%4)
    r=struct.pack('<I',len(h))+h+b''.join(out);z=png(zlib.compress(r,9));q=hashlib.md5(z).hexdigest()[:8];open(D+name+'-'+q+'.png','wb').write(z);size[name]=[len(z),len(r),q]
for f in glob.glob(D+'*'):os.remove(f)
for f in sorted(glob.glob(R+'air/*.bin')):
    n=os.path.basename(f)[:-4];b=open(f,'rb').read();hl=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+hl]);h['mesh']=[m for m in h['mesh'] if not(n=='b744' and m['n']==47)]  # verirrtes Klappenteil ohne Bewegung
    t=sorted({m['t'] for m in h['mesh'] if m['t']})
    if os.path.exists(R+f'air/{n}_det.webp'):t.append(n+'_det.webp')
    put(n,h,b[4+hl:],[(x,R+'air/'+x) for x in t],'tex')
put('welt',{'info':json.load(open(R+'sfo/info.json'))},b'',[(os.path.basename(x),x) for x in sorted(glob.glob(R+'sfo/*')) if not x.endswith(('info.json','d_asph.webp'))],'tex')
put('nav',{},b'',[(os.path.basename(x),x) for x in sorted(glob.glob(R+'navp/*'))],'tex')
import glob;put('flotte',{'typ':json.load(open(R+'ai/flx.json'))},b'',[('mesh.bin',R+'ai/flx.bin')]+[(os.path.basename(f)[5:],f) for f in sorted(glob.glob(R+'ai/flxt_*.webp'))],'tex')
# echte Flughafengebäude je Platz
for f in sorted(glob.glob(R+'airp/*.raw')+glob.glob(R+'gnd/*.raw')):
    n=os.path.basename(f)[:-4];r=open(f,'rb').read();z=png(zlib.compress(r,9));q=hashlib.md5(z).hexdigest()[:8];open(D+n+'-'+q+'.png','wb').write(z);size[n]=[len(z),len(r),q]
g={}
for f in sorted(glob.glob(R+'snd/*.mp3')):
    n=os.path.basename(f)[:-4];p=n.split('_')[0]
    k='start' if p in('cfm','leap','gx','ge','rr') else 'sys' if p in('apu','sys') else 'b789' if p=='b789' else 'alle' if n.startswith('a320_x') or n=='a320_w_rev' else p if p in('a320','b738','b38m','b744','a388','gross') else 'c172' if p=='c' else 'a388' if n=='trent' else 'alle'
    g.setdefault(k,[]).append((n,f))
ln=json.load(open(R+'snd/index.json'))
for k,v in g.items():put('ton_'+k,{'len':{n:ln[n] for n,_ in v if n in ln}},b'',v,'tex')
p=S_+'/boot.js';s=open(p).read();s=re.sub(r'const SIZE=\{.*?\};','const SIZE='+json.dumps(size,separators=(',',':'))+';',s);open(p,'w').write(s);print(size,sum(v[0] for v in size.values())/1e6)
