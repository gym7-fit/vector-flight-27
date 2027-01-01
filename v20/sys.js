'use strict';
// Bordsysteme: Strom, APU, Zapfluft, Treibstoffpumpen und jedes Triebwerk einzeln, vom kalten Flugzeug bis zum Leerlauf
// Anlasszeiten in Sekunden: crank bis Zündung, run bis Leerlauf; n2i Kerndrehzahl im Leerlauf (%)
const ESP={a320:{t:[18,24],n2i:58,eg:[690,480],s:'cfm',r:1,apu:42},a20n:{t:[34,27],n2i:66,eg:[640,470],s:'cfm',r:.9,leap:1,apu:42},a21n:{t:[34,27],n2i:66,eg:[650,475],s:'cfm',r:.9,leap:1,apu:42},b738:{t:[17,25],n2i:60,eg:[680,470],s:'cfm',r:1.03,apu:45},b38m:{t:[36,26],n2i:68,eg:[640,465],s:'cfm',r:.95,leap:1,apu:45},b744:{t:[15,26],n2i:62,eg:[650,440],s:'ge',r:1,apu:52},b789:{t:[18,28],n2i:64,eg:[620,430],s:'ge',r:.86,el:1,apu:60},a388:{t:[24,34],n2i:62,eg:[640,450],s:'rr',r:.74,apu:60},c172:{t:[1.6,1.2],n2i:0,eg:[400,300],s:'c',r:1}};
const SY={on:0,tip:''};
const engN=k=>AC[k].prop?1:k=='b744'||k=='a388'?4:2,famOf=k=>AC[k].prop?'c':k[0]=='a'?'a':k=='b789'?'7':k=='b744'?'4':'b';
function sysInit(st){const k=sim.k,n=engN(k),run=st=='run',pre=st=='pre';sim.E=Array.from({length:n},()=>({x:run?1:0,st:run?2:0,t:run?99:0,egt:run?ESP[k].eg[1]:Math.max(0,WX.temp),lev:run?1:0,sw:0,ig:0,f:1}));
 sim.S={bat:run||pre?1:0,ext:0,apu:pre?2:0,apuT:0,abl:pre?1:0,pump:run||pre?1:0,pack:run||pre?1:0,mode:0,ptu:0,hyd:0,can:1};SY.st=st;SY.au=0;SY.auT=0;sysCalc(0);audio.engReset?.()}
const sysPow=()=>{const s=sim.S;return!s||!!(s.bat||s.ext||s.apu==2||sim.E.some(e=>e.st==2))},sysBleed=()=>{const s=sim.S;return sim.k=='b789'?(s.apu==2||s.ext||sim.E.some(e=>e.st==2)):(s.apu==2&&s.abl)||sim.E.some(e=>e.st==2)};
const engNo=i=>sim.E.length==2&&famOf(sim.k)=='7'?'LR'[i]:String(i+1);
function engLight(e){e.st=1.5;e.t=0;audio.eng?.('run',sim.E.indexOf(e))}
function engStop(i,why){const e=sim.E[i];if(e.st==0)return;const was=e.st;e.st=0;e.t=0;e.sw=0;if(was==2||was==1.5)audio.eng?.('off',i);else audio.eng?.('cut',i);if(why)tMsg(why)}
function engCrank(i){const e=sim.E[i],p=AC[sim.k].prop;if(e.st)return;if(!(p?sim.S.bat:sysBleed()&&sysPow())){tMsg(p?'MASTER BAT required':sim.k=='b789'?'ELECTRICAL POWER required for start':'NO BLEED AIR · APU and APU BLEED required');e.sw=0;return}if(!sim.S.pump&&!p){tMsg('FUEL PUMPS OFF');e.sw=0;return}e.st=1;e.t=0;e.sw=1;audio.eng?.('sta',i)}
// Ein Takt: Zustände, Drehzahlen, Gesamtschub und Giermoment
function sysStep(dt){const s=sim,S=s.S;if(!S)return;const P=ESP[s.k],fam=famOf(s.k);
 if(S.apu==1){S.apuT+=dt;if(!sysPow()){S.apu=0}else if(S.apuT>P.apu){S.apu=2;audio.tick();tMsg(fam=='a'?'APU AVAIL':'APU RUNNING')}}
 s.E.forEach((e,i)=>{e.t+=dt;
  if(e.st==1){const q=clamp(e.t/P.t[0],0,1);e.x=Math.max(e.x,.40*(1-Math.pow(1-q,1.7)));if(!(AC[s.k].prop?S.bat:sysBleed())){engStop(i,'START VALVE CLOSED');return}
   // Airbus: FADEC zündet selbst, sobald der Hauptschalter an ist; Boeing wartet auf den Kraftstoffhebel
   if(q>=1&&e.lev&&S.pump)engLight(e)}
  else if(e.st==1.5){const q=clamp(e.t/P.t[1],0,1);e.x=Math.max(e.x,.40+.60*(q*q*(3-2*q)));const pk=Math.sin(Math.PI*Math.min(1,q*1.05))**.8;e.egt+=((q<.96?lerp(160,P.eg[0],pk):P.eg[1])-e.egt)*Math.min(1,dt*.7);if(q>=1){e.st=2;e.t=0;e.x=1;e.sw=0;if(s.E.filter(o=>o.st==2).length==s.E.length){S.mode=0;if(SY.au)SY.au=0}S.ptu=s.k[0]=='a'&&s.E.filter(o=>o.st==2).length==1&&s.E.length==2?11:S.ptu}}
  else if(e.st==2){e.x+=(1-e.x)*Math.min(1,dt);const w=clamp((s.n1-.2)/.8,0,1);e.egt+=(P.eg[1]+(P.eg[0]+190-P.eg[1])*w-e.egt)*Math.min(1,dt*.5);if(!e.lev||!S.pump&&!AC[s.k].prop&&e.t>9)engStop(i,e.lev?'FUEL PRESSURE LOW · ENGINE '+engNo(i)+' FLAMEOUT':'')}
  else{e.x*=Math.exp(-dt/(e.x>.25?9:16)*(AC[s.k].prop?14:1));if(e.x<.002)e.x=s.v.length()>70?.12:0;e.egt+=(Math.max(WX.temp,0)+e.x*220-e.egt)*Math.min(1,dt*.03)}});
 if(S.ptu>0)S.ptu-=dt;sysCalc(dt);if(SY.au)autoStart(dt)}
function sysCalc(){const s=sim,a=s.a,N=s.E.length,A=ENGP(s.k);let f=0,y=0;s.E.forEach((e,i)=>{const on=e.st==2?1:0;f+=on/N;y+=(on?1:0)*A[i]});s.ef=f;s.ay=y/N;s.pow=sysPow()?1:0}
const ENGP=k=>({a320:[-5.75,5.75],a20n:[-5.63,5.63],a21n:[-5.63,5.63],b738:[-4.9,4.9],b38m:[-5.14,5.14],b789:[-9.42,9.42],b744:[-21.2,-13.5,13.5,21.2],a388:[-25.7,-14.9,14.9,25.7],c172:[0]}[k]);
const eN1=i=>{const e=sim.E?.[i%sim.E.length];return!e||e.st==2?sim.n1:e.x*.2},eN2=i=>{const e=sim.E?.[i%sim.E.length],P=ESP[sim.k];return!e||e.st==2?(P.n2i+(99-P.n2i)*Math.pow(clamp((sim.n1-.2)/.8,0,1),.6)):e.x*P.n2i};
// Besatzung startet selbst: Reihenfolge wie im Handbuch
const ORD=k=>({2:k[0]=='a'?[0,1]:[1,0],4:[3,2,1,0],1:[0]}[engN(k)]);
function autoStart(dt){const S=sim.S,k=sim.k;if((SY.auT+=dt)<1.6)return;SY.auT=0;const p=AC[k].prop,go=f=>{f();audio.tick();engUI()};if(!S.bat)return go(()=>S.bat=1);if(!p){if(!S.apu&&!sim.E.some(e=>e.st==2))return go(()=>{S.apu=1;S.apuT=0;audio.apu?.(1)});if(S.apu==1)return;if(!S.abl&&k!='b789')return go(()=>S.abl=1);if(!S.pump)return go(()=>S.pump=1);if(!S.mode&&k[0]=='a')return go(()=>S.mode=1)}
 for(const i of ORD(k)){const e=sim.E[i];if(e.st==2)continue;if(e.st==0)return go(()=>{if(k[0]=='a'||p||k=='b789')e.lev=1;engCrank(i)});if(e.st==1&&!e.lev&&e.t>ESP[k].t[0]*.8)return go(()=>e.lev=1);if(e.st<2)return}
 if(!S.pack)return go(()=>S.pack=1);if(S.apu==2&&!p)return go(()=>{S.apu=0;S.abl=0;audio.apu?.(0)});SY.au=0;tMsg('ENGINE START COMPLETE')}
// nächster Schritt als Hinweis
function sysHint(){const S=sim.S,k=sim.k,f=famOf(k);if(!S||!sim.on||sim.E.every(e=>e.st==2))return'';if(f=='c')return!S.bat?'MASTER ON':!sim.E[0].lev?'MIXTURE RICH':sim.E[0].st?'':'MAGNETOS START';if(!sysPow())return f=='a'?'BAT 1+2 ON':'BATTERY ON';if(!S.apu&&!sim.E.some(e=>e.st==2))return f=='a'?'APU MASTER · START':'APU START';if(S.apu==1)return'APU STARTING · '+Math.max(0,Math.ceil(ESP[k].apu-S.apuT))+' s';if(!S.abl&&f!='7'&&S.apu==2)return'APU BLEED ON';if(!S.pump)return'FUEL PUMPS ON';if(f=='a'&&!S.mode)return'ENG MODE SEL · IGN/START';
 const a=sim.E.findIndex(e=>e.st==1||e.st==1.5);if(a>=0){const e=sim.E[a];return e.st==1&&!e.lev?(eN2(a)>20?'ENG '+engNo(a)+' FUEL · '+(f=='b'?'START LEVER IDLE':'RUN'):'ENG '+engNo(a)+' MOTORING · N2 '+eN2(a).toFixed(0)+'%'):'ENG '+engNo(a)+(e.st==1?' CRANKING':' LIGHT-OFF')+' · N2 '+eN2(a).toFixed(0)+'%'}
 const i=ORD(k).find(i=>sim.E[i].st==0);return'ENG '+engNo(i)+(f=='a'?' MASTER ON':f=='b'?' START · GRD':' START')}
// Bedienfeld
function sysRows(){const S=sim.S,f=famOf(sim.k),b=(id,n,v,on,c='')=>({id,n,v,on,c});const R=[b('bat',f=='a'?'BAT 1+2':f=='c'?'MASTER':'BATTERY',S.bat?'ON':'OFF',S.bat)];
 if(f!='c')R.push(b('ext',f=='b'?'GRD PWR':'EXT PWR',sim.on&&sim.v.length()<1?(S.ext?'ON':'AVAIL'):'—',S.ext),b('apu',f=='a'?'APU MASTER':'APU',['OFF','START','AVAIL'][S.apu],S.apu==2,S.apu==1?'am':''));
 if(f!='c'&&f!='7')R.push(b('abl','APU BLEED',S.abl?'ON':'OFF',S.abl));if(f!='c')R.push(b('pump','FUEL PUMPS',S.pump?'ON':'OFF',S.pump),b('pack','PACKS',S.pack?(f=='a'?'ON':'AUTO'):'OFF',S.pack));if(f=='a')R.push(b('mode','ENG MODE',S.mode?'IGN/START':'NORM',S.mode));return R}
function engUI(){const p=$('eng');if(!p||p.hidden||!sim.S)return;const S=sim.S,f=famOf(sim.k),N=sim.E.length;const H='<div class="r">'+sysRows().map(r=>`<button data-s="${r.id}" aria-pressed="${!!r.on}" class="${r.c}">${r.n}<b>${r.v}</b></button>`).join('')+`<button data-s="auto" aria-pressed="${!!SY.au}" class="au">AUTO START<b>${SY.au?'RUNNING':sim.E.every(e=>e.st==2)?'SHUT DOWN':'PRESS'}</b></button></div><div class="e">`+sim.E.map((e,i)=>{const st=e.st==2?'AVAIL':e.st==1.5?'LIGHT-OFF':e.st==1?'MOTORING':e.x>.03?'SPOOL DOWN':'OFF';return`<div class="${e.st==2?'ok':e.st?'am':''}"><i>${f=='c'?'ENGINE':'ENG '+engNo(i)} · ${st}</i>${f=='c'?`<u>RPM ${Math.round(e.st==2?650+clamp((sim.n1-.2)/.8,0,1)*2050:e.x*650)}</u>`:`<u>N2 ${eN2(i).toFixed(1)}</u><u>N1 ${(eN1(i)*100).toFixed(1)}</u><u>EGT ${Math.round(e.egt)}°</u>`}<span>${f=='a'?'':`<button data-e="${i}" data-a="sw" aria-pressed="${!!e.sw}">${f=='c'?'MAGNETOS':'START'}<b>${f=='c'?(e.st?'BOTH':e.lev?'START':'OFF'):f=='b'?(e.sw?'GRD':e.st==2?'AUTO':'OFF'):e.sw?'START':'NORM'}</b></button>`}<button data-e="${i}" data-a="lev" aria-pressed="${!!e.lev}">${f=='a'?'MASTER':f=='b'?'START LEVER':f=='c'?'MIXTURE':'FUEL CTRL'}<b>${f=='a'?(e.lev?'ON':'OFF'):f=='b'?(e.lev?'IDLE':'CUTOFF'):f=='c'?(e.lev?'RICH':'CUTOFF'):e.lev?'RUN':'CUTOFF'}</b></button></span></div>`}).join('')+'</div>';if(p.dataset.h!=H){p.innerHTML=H;p.dataset.h=H;p.style.setProperty('--n',N)}}
function sysAct(id){const S=sim.S,f=famOf(sim.k),tg=k=>S[k]=S[k]?0:1;if(id=='auto'){if(sim.E.every(e=>e.st==2)){if(!sim.on)return;sim.in.brk=1;sim.E.forEach((e,i)=>{e.lev=0;engStop(i)});tMsg('ENGINE SHUT DOWN')}else{SY.au=SY.au?0:1;SY.auT=9}return}
 if(id=='apu'){if(S.apu){S.apu=0;S.apuT=0;S.abl=0;audio.apu?.(0)}else if(!sysPow())tMsg((f=='a'?'BAT 1+2':'BATTERY')+' OFF');else{S.apu=1;S.apuT=0;audio.apu?.(1)}}
 else if(id=='ext'){if(sim.on&&sim.v.length()<1)tg('ext')}else tg(id);if(id=='bat')audio.sys?.(S.bat?'sys_bat':'sys_sw');if(id=='ext')audio.sys?.('sys_ext')}
function engAct(i,a){const e=sim.E[i],f=famOf(sim.k);if(a=='sw'){if(e.st==1){engStop(i);return}if(e.st==0){if(f=='c'&&!e.lev){tMsg('MIXTURE CUTOFF');return}engCrank(i)}else if(f=='c'){engStop(i)}return}
 if(f=='a'){e.lev=e.lev?0:1;if(!e.lev)engStop(i);else if(e.st==0){if(!sim.S.mode){tMsg('ENG MODE SELECTOR · IGN/START required');e.lev=0;return}engCrank(i);if(!e.st)e.lev=0}return}
 e.lev=e.lev?0:1;if(!e.lev&&e.st>1)engStop(i);else if(e.lev&&e.st==1&&eN2(i)<18&&f!='c'&&sim.k!='b789')tMsg('N2 below 20% · fuel too early')}
