'use strict';
// Ton: echte Aufnahmen (data/ton_*.bin), je nach Schub, Blickwinkel, Entfernung und Sitzplatz gemischt
const audio=(()=>{let c,bus={},L={},B={},cur,ls=9999,gpT=0,flT=0,wl='',lastD=0,view1=-1;const buf={},pend={},LEN={};
 // je Flugzeug: Aufnahmen des eigenen Triebwerkstyps (CFM56, CF6, Trent)
 const JET={a320:{x:'a320',p:1},b738:{x:'a320',p:1.02,hi:1,w:'b738',g:1.05},b38m:{x:'gross',p:1,hi:1,w:'b38m',g:.82,l:1},b744:{x:'gross',p:.86,hi:1,w:'gross',g:1.18},a388:{x:'gross',p:.76,hi:1,w:'gross',g:1.06,tr:1}};
 const G=(v,d)=>{const x=c.createGain();x.gain.value=v;x.connect(d);return x};
 const packs={},packOf=n=>{const p=n.split('_')[0];return'ton_'+(n.startsWith('a320_x')||n=='a320_w_rev'?'alle':['a320','b738','b38m','b744','a388','gross'].includes(p)?p:p=='c'?'c172':n=='trent'?'a388':'alle')};
 async function get(n){if(buf[n])return buf[n];return pend[n]??=(async()=>{const k=packOf(n),P=await (packs[k]??=getPack(k).catch(e=>{delete packs[k];delete pend[n];throw e}));LEN[n]=P.h.len[n];const a=P.raw(n);return buf[n]=await new Promise((s,f)=>c.decodeAudioData(a,s,f))})()}
 function lp(key,n,b){if(L[key])return;const o=L[key]={g:G(0,bus[b]),v:0,r:1};o.pan=c.createStereoPanner?c.createStereoPanner():null;if(o.pan){o.g.disconnect();o.g.connect(o.pan).connect(bus[b])}
  get(n).then(async x=>{if(L[key]!==o)return;const s=c.createBufferSource();s.buffer=x;s.loop=true;const len=LEN[n];s.loopStart=.08;s.loopEnd=.08+len;s.connect(o.g);s.start(0,Math.random()*len);o.s=s}).catch(()=>{})}
 function set(key,v,r,p){const o=L[key];if(!o)return;const t=c.currentTime;o.g.gain.setTargetAtTime(clamp(v,0,2.5),t,.07);if(o.s&&r)o.s.playbackRate.setTargetAtTime(clamp(r,.3,2.6),t,.09);if(o.pan&&p!=null)o.pan.pan.setTargetAtTime(clamp(p,-1,1),t,.15)}
 function one(n,v=1,b='int',r=1){if(!c)return;get(n).then(x=>{if(c.state!='running')return;const s=c.createBufferSource();s.buffer=x;s.playbackRate.value=r;s.connect(G(v,bus[b]));s.start()}).catch(()=>{})}
 return{init(){try{if(!c){c=new (window.AudioContext||webkitAudioContext);const co=c.createDynamicsCompressor();co.threshold.value=-14;co.ratio.value=5;co.attack.value=.004;co.release.value=.25;co.connect(c.destination);bus.m=G(.95,co);bus.int=G(1,bus.m);bus.voice=G(.95,bus.m);
    // Außenklang: Luftdämpfung mit der Entfernung und Echo vom Gelände
    bus.air=c.createBiquadFilter();bus.air.type='lowpass';bus.air.frequency.value=16000;bus.air.connect(bus.m);bus.ext=G(1,bus.air);const n=c.sampleRate*2.6|0,ir=c.createBuffer(2,n,c.sampleRate);for(let k=0;k<2;k++){const d=ir.getChannelData(k);let l=0;for(let i=0;i<n;i++){const t=i/n;l+=((Math.random()*2-1)-l)*lerp(.5,.06,t);d[i]=l*Math.exp(-t*5.5)*(i<c.sampleRate*.03?i/(c.sampleRate*.03):1)}}const cv=c.createConvolver();cv.buffer=ir;bus.wet=G(.2,cv);cv.connect(bus.m);bus.air.connect(bus.wet)}
   c.resume();if(cur!=cfg.k){for(const o of Object.values(L)){try{o.s?.stop()}catch{}o.g.disconnect();o.pan?.disconnect()}L={};cur=cfg.k;const j=JET[cur];
    if(j){for(const n of ['rum','far','rev','buzz'])lp('x_'+n,j.x+'_x_'+n,'ext');if(cur=='a320'){for(const n of ['idle','idleR','spool'])lp('x_'+n,'a320_x_'+n,'ext');for(const n of ['idle','low','hum','comb','buzz','rev']){lp('c_'+n,'a320_c_'+n,'int');lp('w_'+n,'a320_w_'+n,'int')}}
     else if(j.l){for(const [n,q] of [['lo'],['wh'],['wh2','wh'],['core','wh'],['bz'],['bz2','bz'],['ru'],['gr'],['gr2','gr']])for(const z of 'xcw')lp(z+'_'+n,'b38m_'+z+'_'+(q||n),z=='x'?'ext':'int');lp('w_rev','a320_w_rev','int')}
     else{for(const n of ['lo','mid','hi']){lp('x_'+n,(j.s||cur)+'_x_'+n,'ext');lp('c_'+n,(j.s||cur)+'_c_'+n,'int');lp('w_'+n,j.w+'_w_'+n,'int')}lp('w_rev','a320_w_rev','int');if(j.tr)lp('x_tr','trent','ext')}lp('air','air','int');lp('stall',AC[cur].fbw?'cricket':'shaker','voice');lp('flap','flap','int')}
    else{lp('eng','c_eng','ext');lp('engI','c_eng','int');lp('idle','c_idle','ext');lp('idleI','c_idle','int');lp('stall','c_stall','int');lp('flap','c_flap','int')}
    lp('rain','regen','ext');lp('rainC','regen_c','int');
    lp('windP','wind_p','int');lp('windC','wind_c','int');lp('windX','a320_x_far','ext');lp('rollI',j?'roll_c':'c_roll','int');lp('rollX',j?'roll_x':'c_roll','ext');lp('grass','grass','int');
    for(const n of j?['touch','screech','gear','crash','click','crc',AC[cur].fbw?'apoff':'b_apoff']:['screech','crash','click','kapoff'])get(n).catch(()=>{})}
   if(cur=='c172'&&cfg.start=='bahn')one('c_start',.8);ls=9999;gpT=flT=0}catch(e){c=null}},
  upd(dt){if(!c||c.state!='running')return;const s=sim,a=s.a,n=s.n1,j=JET[cur],v=s.ias/KT,t=c.currentTime,ins=view==1||view==2,ck=view==1,cb=view==2,rel=camera.position.clone().sub(s.p),d=Math.max(rel.length(),1);rel.divideScalar(d);
   const ca=rel.dot(s._f),front=sst(-.35,.75,ca),rear=sst(.5,-.6,ca),vr=ins?0:s.v.dot(rel),dop=(view==3||view==4)?340/(340-clamp(vr,-250,250)):1,cr=new THREE.Vector3(1,0,0).applyQuaternion(camera.quaternion),np=cr.dot(s._f)*Math.min(1,60/d);
   const ref=a.prop?14:60,at=ins?0:Math.min(1.1,Math.pow(ref/Math.max(d,ref*.6),(view==3||view==4)?.62:.55)),far=sst(200,1500,d);
   bus.air.frequency.setTargetAtTime(700+15500*Math.exp(-d/1100),t,.15);bus.wet.gain.setTargetAtTime(ins?0:.12+.4*sst(80,1500,d),t,.3);
   if(j){const p=j.p,q=(j.g||1),id=1-sst(.32,.72,n),sp=sst(.24,.5,n)*(1-.45*sst(.75,1,n)),bz=sst(.7,.95,n),ru=Math.pow(clamp((n-.18)/.82,0,1),1.7),rv=s.rev,Ck=ck?1:0,Wv=cb?1:0,mi=sst(.26,.5,n)*(1-sst(.68,.92,n)),hi=sst(.55,.92,n);
    set('x_rum',at*(.05+ru*1.5)*(.4+.75*rear)*(1-far*.4)*q,(.72+n*.32)*Math.sqrt(p)*dop,-np*.6);set('x_far',at*(.04+ru*1.1)*(.35+far)*q,(.8+n*.25)*p*dop,-np*.3);set('x_rev',at*rv*1.2,p*dop,0);set('x_buzz',at*bz*(.12+1.05*front)*(cur=='a320'?1.05:.7),(.52+n*.5)*p*dop,np*.8);set('air',ins?.1:0,1);
    if(cur=='a320'){set('x_idle',at*id*(.25+.75*front)*.9,(.86+n*.7)*dop,np*.7);set('x_idleR',at*id*(.2+.8*rear)*.7,(.86+n*.7)*dop,-np*.7);set('x_spool',at*sp*(.35+.65*front)*.62,(.55+n*.62)*dop,np*.7);
     set('c_idle',Ck*id*.38,.9+n*.45);set('c_low',Ck*sst(.22,.45,n)*(1-sst(.65,.9,n))*.32,.6+n*.85);set('c_hum',Ck*sst(.35,.8,n)*.34,.6+n*.45);set('c_comb',Ck*ru*.5,.8+n*.22);set('c_buzz',Ck*bz*.52,.5+n*.52);set('c_rev',Ck*rv*.7,1);
     set('w_idle',Wv*id*.6,.9+n*.45);set('w_low',Wv*sst(.22,.45,n)*(1-sst(.65,.9,n))*.45,.6+n*.85);set('w_hum',Wv*sst(.35,.8,n)*.45,.6+n*.45);set('w_comb',Wv*(.06+ru*.95),.8+n*.22);set('w_buzz',Wv*bz*.62,.5+n*.52);set('w_rev',Wv*rv*1.1,1)}
    else if(j.l){// LEAP-1B: echte Aufnahmen, Tonhöhe folgt durchgehend der Fandrehzahl; Kernwelle läuft beim Hochfahren voraus, zwei Triebwerke leicht verstimmt
     const dn=clamp((n-(L.pn??n))/Math.max(dt,.004),-.3,.3);L.pn=n;L.ac=lerp(L.ac||0,clamp(dn/.11,0,1),Math.min(1,dt*2.5));L.n2=lerp(L.n2??.6,.58+.42*Math.pow(clamp((n-.2)/.8+dn*1.6,0,1),.62),Math.min(1,dt*1.5));
     const lo=1-sst(.3,.62,n),wh=(.10+.9*sst(.24,.52,n))*(1-.5*sst(.74,.95,n))*(1+.45*L.ac),bs=sst(.74,.93,n),jet=Math.pow(clamp((n-.2)/.8,0,1),1.8),r1=n/.47,r2=n/.96,w1=1+.0035*Math.sin(t*.31),d2=.9945+.002*Math.sin(t*.23),co=L.n2*2.6;
     const lay=(z,g,F,B,q)=>{set(z+'_lo',g*(lo*.42+.04)*F,(.88+n*.42)*dop,np*.6);set(z+'_wh',g*wh*.58*F,r1*w1*dop,np*.7+.12);set(z+'_wh2',g*wh*.5*F,r1*d2*dop,np*.7-.12);set(z+'_core',g*(.035+.17*L.ac*(1-bs))*F*q,co*dop,np*.5);set(z+'_bz',g*bs*.85*F,r2*w1*dop,np*.8+.1);set(z+'_bz2',g*bs*.68*F,r2*d2*dop,np*.8-.1);set(z+'_ru',g*jet*1.75*B,.93+n*.08,-np*.4);const ro=sst(.5,.8,n)*(1+.35*L.ac)*(1-.12*sst(.9,1,n));set(z+'_gr',g*ro*1.15*(.45*F+.55*B),r2*w1*dop,.1);set(z+'_gr2',g*ro*.8*(.45*F+.55*B),r2*d2*.992*dop,-.1)};
     if(ins){lay('x',0,1,1,1);lay('c',Ck*.5,1,.8,.7);lay('w',Wv*.72,.85,1.05,.5)}else{lay('x',at*.95,.32+.78*front,.35+.75*rear,1);lay('c',0,1,1,1);lay('w',0,1,1,1)}set('x_buzz',0,1);set('w_rev',Wv*rv*.8+Ck*rv*.35,.92)}
    else{set('x_lo',at*(id*.75+.1)*(.3+.75*front)*2.3,(.78+n*.75)*dop,np*.7);set('x_mid',at*mi*(.3+.8*front)*.62,(.62+n*.62)*dop,np*.7);set('x_hi',at*hi*(.25+.9*front)*.6,(.55+n*.45)*dop,np*.7);set('x_tr',at*sst(.25,.6,n)*(.2+front)*.32,(.45+n*.65)*dop,np*.6);
     for(const [k,g] of [['c',Ck*.62],['w',Wv*.95]]){set(k+'_lo',g*(id*.75+.12),.84+n*.55);set(k+'_mid',g*mi*.8,.62+n*.65);set(k+'_hi',g*hi*1.05*q,.6+n*.4)}set('w_rev',Wv*rv*.9+Ck*rv*.4,p)}}
   else{const w=clamp((n-.2)/.8,0,1),rpm=650+w*2050+clamp(v-60,-40,60)*3,ii=1-sst(900,1500,rpm),e=.42+.5*w;set('eng',at*e*(1-ii)*1.5,(rpm*.000434+.01)*dop,0);set('engI',ins?e*(1-ii)*.95:0,rpm*.000434+.01);set('idle',at*ii*1.1,(.7+rpm/2600)*dop,0);set('idleI',ins?ii*.75:0,.7+rpm/2600)}
   const w=clamp(v/330,0,1.1),sl=Math.sin(s.beta||0),bf=1+.35*Math.sin(t*2.1)*Math.sin(t*.77);set('windP',ck||(!j&&cb)?Math.pow(j?w:v/160,1.5)*(j?1.0:.55)*(1+s.sp*.25+s.gp*(j?.22:0)):0,.75+w*.5);set('windC',cb&&j?(.08+Math.pow(w,1.3)*.9)*(1+s.sp*.6*bf+s.gp*.25):0,.85+w*.25);
   set('windX',ins?0:Math.pow(w,1.4)*.5*Math.min(1,120/d)*(1+s.sp+s.flp*.12+(j?s.gp*.4:0)),1.35+w*.3,0);
   set('rain',ins?0:WX.rain*.5,1);set('rainC',ins&&s.p.y<WX.base?WX.rain*(.35+clamp(v/250,0,1)*.6):0,.9+v/600);
   const gv=s.v.length(),ro=s.on?clamp(gv/65,0,1)**.8:0,pav=onPaved(s.p.x,s.p.z);set('rollI',ins&&pav?ro*(j?.85:.6):0,.55+gv/90);set('rollX',!ins&&pav?ro*.4*Math.min(1,60/d):0,.6+gv/110,0);set('grass',!pav&&s.on?ro*1.1+(gv>1?.15:0):0,.6+gv/70);
   set('stall',s.stall||(a.prop&&s.air>2&&s.alpha>s.as-.05)?(a.prop?.5:.55):0,a.prop?clamp(.9+(s.alpha-s.as)*3,.8,1.2):1);
   const mv=Math.abs(s.flp-s.fl)>.02;set('flap',mv&&(ins||d<150)?(cb?.5:ck?.22:.12):0,1);if(j&&s.gp!=lastD&&(s.gp>0&&s.gp<1)&&t-gpT>11){gpT=t;one('gear',ins?.75:.35)}lastD=s.gp;
   if(j&&s.stall&&t-flT>1.6&&a.fbw){flT=t;one('stallv',.9,'voice')}},
  beep(k){if(!c)return;if(k==3)one(AC[cur].prop?'kapoff':AC[cur].fbw?'apoff':'b_apoff',.6,'voice');else if(!AC[cur].prop)one('crc',.35,'voice')},
  tick(){one('click',.35)},
  thump(f){if(!c)return;if(f>=4){one('crash',1.1);return}const j=JET[cur],h=clamp(.35+f*.3,.3,1.3);if(j)one('touch',h*(view==1||view==2?1:.6),'int',f>1.6?.85:1);one('screech',(view==1||view==2?.22:.55)*(j?1:.6),'ext');one('screech',.14,'int')},
  thunder(d){if(!c||c.state!='running')return;const n='donner'+[1,2,4][Math.random()*3|0];setTimeout(()=>one(n,clamp(2600/d,.15,1.3)*(view==1||view==2?.5:1),'int',.9+Math.random()*.15),d/343*1000)},
  gp(n){if(JET[cur])one('g_'+n,1,'voice')},
  calls(){if(!JET[cur])return;const h=sim.ra/FT,A=AC[cur].fbw;if(sim.v.y<0&&!sim.on)for(const n of [1000,500,100,50,40,30,20,10]){if(ls>n&&h<=n){one(n==20&&A&&sim.in.thr>.03?'a_retard':(A?'a_':'b_')+n,1,'voice');break}}ls=h},
  hush(){try{speechSynthesis.cancel()}catch{}try{c?.suspend()}catch{}},wake(){if(c&&c.state!='running')c.resume()},dbg(){return{st:c?.state,L:Object.fromEntries(Object.entries(L).map(([k,o])=>[k,[+o.g.gain.value.toFixed(2),!!o.s]])),bus}}}})();
