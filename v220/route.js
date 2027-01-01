'use strict';
// Flugroute: Erdkoordinaten, aktive Landebahn, Streckenführung für Autopilot und Anzeigen
const GEO=(()=>{const r=SFD[5][0],la=DE?INF.lat:(r[2]+r[4])/2,lo=DE?INF.lon:(r[3]+r[5])/2,R=6378137,mx=l=>R*l*D2R,my=b=>R*Math.log(Math.tan(Math.PI/4+b*D2R/2)),k=Math.cos(la*D2R),x0=mx(lo),y0=my(la),c=Math.cos(INF.crs),s=Math.sin(INF.crs);
 return{loc(b,l){const e=(mx(l)-x0)*k,n=(my(b)-y0)*k;return[e*c-n*s,-(e*s+n*c)]},ll(x,z){const e=(x*c-z*s)/k+x0,n=(-x*s-z*c)/k+y0;return[(2*Math.atan(Math.exp(n/R))-Math.PI/2)/D2R,e/R/D2R]},
  dist(a,b){const p=Math.PI/180,u=Math.sin((b[0]-a[0])*p/2)**2+Math.cos(a[0]*p)*Math.cos(b[0]*p)*Math.sin((b[1]-a[1])*p/2)**2;return 12742017.6*Math.asin(Math.sqrt(u))},brg(a,b){const p=Math.PI/180,y=Math.sin((b[1]-a[1])*p)*Math.cos(b[0]*p),x=Math.cos(a[0]*p)*Math.sin(b[0]*p)-Math.sin(a[0]*p)*Math.cos(b[0]*p)*Math.cos((b[1]-a[1])*p);return Math.atan2(y,x)}}})();
globalThis.GEO_LL=()=>{const s=typeof sim!='undefined'&&sim;return s&&Number.isFinite(s.p.x)?GEO.ll(s.p.x,s.p.z):null};
const apRec=k=>k=='KSFO'?SFD:APD.find(a=>a[0]==k);
// Bahn in örtlichen Koordinaten: Mitte, Landerichtung a, halbe Länge l, Höhe
function rwLoc(k,n){if(!DE&&k=='KSFO'){const N=[['28R','10L'],['28L','10R'],['19L','01R'],['19R','01L']];for(let i=0;i<4;i++){const j=N[i].indexOf(n);if(j>=0){const[x,z,a,l]=INF.runways[i];return{ap:k,n,x,z,a:a+(j?Math.PI:0),l,el:EL,dt:0}}}return null}
 const r=apRec(k)?.[5].find(r=>r[0]==n||r[1]==n);if(!r)return null;if(DE){const A=APL.find(a=>a.k==k);for(const q of A.r){const j=q.n.indexOf(n);if(j>=0)return{ap:k,n,x:q.d[0],z:q.d[1],a:q.d[2]+(j?Math.PI:0),l:q.d[3],el:A.el,dt:q.dt[j]||0}}}
 const he=r[1]==n,p=GEO.loc(...(he?[r[4],r[5]]:[r[2],r[3]])),t=GEO.loc(...(he?[r[2],r[3]]:[r[4],r[5]]));return{ap:k,n,x:(p[0]+t[0])/2,z:(p[1]+t[1])/2,a:Math.atan2(t[0]-p[0],p[1]-t[1]),l:Math.hypot(t[0]-p[0],t[1]-p[1])/2,el:(r[9]+r[10])/2,dt:0}}
const rwNames=k=>(apRec(k)?.[5]||[]).filter(r=>r[6]>17).flatMap(r=>[r[0],r[1]]).sort();
const AP_=INF.ap||'KSFO',RW_=INF.rw||'28R';
let ACT=rwLoc(AP_,RW_);ACT.td=ACT.l-(RL-TD);
const actP=(p,A=ACT)=>{const c=Math.cos(A.a),s=Math.sin(A.a),x=p.x-A.x,z=p.z-A.z;return{u:x*c+z*s,v:-x*s+z*c}},rwPt=(A,u,v)=>{const c=Math.cos(A.a),s=Math.sin(A.a);return[A.x+u*c-v*s,A.z+u*s+v*c]};
function setAct(k,n){if(ACT.ap==k&&ACT.n==n)return;const r=rwLoc(k,n);if(!r)return;r.td=r.l-300-Math.min(600,r.dt);ACT=r;lights.move(r)}
// ---- Plan: {dep,depR,sid,sidT,wp:[{n,b,l,k}],arr,arrR,star,starT,app,crz} ----
let NAV=null;const RT={pts:[],i:0,on:0};
// Standplätze aus Daten mit versetzter Lage wie Rollwege und Vorfeld (conv/gnd.py, fit) verschieben: [Ost m, Süd m, Drehung Grad, Mitte]
const STSH={"EDDV":[-16.77,-18.5,0.0,52.467602,9.676212],"EDDR":[18.92,-3.06,0.0,49.2146,7.1102],"EDHL":[-19.04,14.08,0.0,53.804837,10.716769],"EDDE":[-0.18,-0.27,-1.02,50.97981,10.958102]},stShift=S=>{for(const k in STSH){const[e,s,w,b,l]=STSH[k],c=Math.cos(w*D2R),n=Math.sin(w*D2R),m=111250,f=m*1.0013*Math.cos(b*D2R);for(const q of S[k]||[]){const x=(q[2]-l)*f,z=(b-q[1])*m;q[1]=b-(x*n+z*c+s)/m;q[2]=l+(x*c-z*n+e)/f;q[3]=(q[3]+w+360)%360}}return S};
const navReady=(async()=>{const P=await getPack('nav'),n=new TextDecoder().decode(P.raw('fix.txt')).split(','),d=new DataView(P.raw('fix.bin')),B=new Float32Array(n.length),L=new Float32Array(n.length),K=new Uint8Array(n.length);for(let i=0;i<n.length;i++){B[i]=d.getInt32(i*12,true)/1e6;L[i]=d.getInt32(i*12+4,true)/1e6;K[i]=d.getUint8(i*12+8)}const j=JSON.parse(new TextDecoder().decode(P.raw('nav.json'))),by=new Map;n.forEach((q,i)=>{const a=by.get(q);a?a.push(i):by.set(q,[i])});NAV={n,B,L,K,by,seg:new Uint32Array(P.raw('awy.bin')),aw:j.aw,pr:j.pr,st:stShift(j.st)};return NAV})();navReady.catch(e=>bLog('Flugplandaten: '+e.message));
const procs=(k,t,r)=>(NAV?.pr[k]?.[t]||[]).filter(q=>!r||!q[1].length||q[1].includes(r));
const pcW=w=>w.map(q=>({n:q[0],b:q[1],l:q[2],alt:q[3],c:q[4],sp:q[5]}));
// Aus dem Plan werden Streckenpunkte mit Höhenvorgaben
function buildRoute(p){const o=[];if(!p?.dep||!NAV)return o;const add=(l,s)=>{for(const w of l){const q=o[o.length-1];if(q&&GEO.dist([q.b,q.l],[w.b,w.l])<250)continue;o.push({...w,s})}};
 const R=p.depR&&rwLoc(p.dep,p.depR);if(R){const[x,z]=rwPt(R,0,-R.l-900),q=GEO.ll(x,z);add([{n:'RW'+p.depR,b:q[0],l:q[1]}],'dep')}
 const S=p.sid&&procs(p.dep,0,p.depR).find(q=>q[0]==p.sid);if(S){add(pcW(S[2]),'sid');const t=S[3].find(t=>t[0]==p.sidT);if(t)add(pcW(t[1]),'sid')}
 add((p.wp||[]).map(w=>({n:w.n,b:w.b,l:w.l,alt:0})),'wp');
 const T=p.star&&procs(p.arr,1,p.arrR).find(q=>q[0]==p.star);if(T){const t=T[3].find(t=>t[0]==p.starT);if(t)add(pcW(t[1]),'star');add(pcW(T[2]),'star')}
 const L=p.arr&&p.arrR&&rwLoc(p.arr,p.arrR);if(L){const th=L.l-Math.min(600,L.dt||0),g=(n,v,alt,s)=>{const[x,z]=rwPt(L,0,v),q=GEO.ll(x,z);return{n,b:q[0],l:q[1],alt,c:0,s}};const Ap=p.app&&procs(p.arr,2,p.arrR).flatMap(a=>a[3].concat(a[2].length?[['Direct',[]]]:[]).map(t=>({n:a[0]+(t[0]=='Direct'?'':' · '+t[0]),w:[...t[1],...a[2]]}))).find(a=>a.n==p.app);if(Ap)add(pcW(Ap.w),'app');
  // Endanflug auf der verlängerten Mittellinie, falls das Verfahren ihn nicht schon enthält
  const q=o[o.length-1],v=q&&actP({x:GEO.loc(q.b,q.l)[0],z:GEO.loc(q.b,q.l)[1]},L);if(!(v&&Math.abs(v.u)<900&&v.v>th+5000)){if(v&&(v.v<th+22000||Math.abs(Math.atan2(v.u,v.v-th-18500))>.9)&&Math.abs(v.u)<1e6){const s=Math.sign(v.u)||1;if(v.v<th+12000){const W=(n,u,w)=>{const[x,z]=rwPt(L,u,w),c=GEO.ll(x,z);return{n,b:c[0],l:c[1],alt:Math.round(L.el/FT/100)*100+4000,c:0}};if(v.v<th)add([W('DWIND',s*9000,th+1000)],'app');add([W('BASE',s*9000,th+21000)],'app')}}add([g('FI'+p.arrR,th+18500,Math.round(L.el/FT/100)*100+3000)],'app')}
  o.push({...g('RW'+p.arrR,th,0),s:'rwy'})}
 let d=0;o.forEach((w,i)=>{const[x,z]=GEO.loc(w.b,w.l);w.x=x;w.z=z;if(i)d+=Math.hypot(x-o[i-1].x,z-o[i-1].z);w.d=d});return o}
function setPlan(p){cfg.fp=p;save();RT.pts=buildRoute(p);RT.i=Math.min(1,RT.pts.length-1);RT.off=0;if(p?.arr&&p.arrR)setAct(p.arr,p.arrR)}
// Nächsten Punkt suchen, wenn mitten im Flug geplant wird
function joinRoute(){const P=RT.pts;if(P.length<2||!sim)return;if(sim.on){RT.i=1;return}let b=1e12,k=1;for(let i=1;i<P.length;i++){const a=P[i-1],c=P[i],dx=c.x-a.x,dz=c.z-a.z,L=dx*dx+dz*dz||1,t=clamp(((sim.p.x-a.x)*dx+(sim.p.z-a.z)*dz)/L,0,1),d=Math.hypot(a.x+dx*t-sim.p.x,a.z+dz*t-sim.p.z);if(d<b){b=d;k=i}}RT.i=k}
const rtLeft=()=>{const P=RT.pts,w=P[RT.i];return w?Math.hypot(w.x-sim.p.x,w.z-sim.p.z)+P[P.length-1].d-w.d:0};
// Autopilot folgt der Route: seitlich (NAV) und in der Höhe (VNAV)
function routeStep(dt){const A=sim.mcp,P=RT.pts;if(!A||P.length<2)return;const s=sim,V=Math.max(40,Math.hypot(s.v.x,s.v.z)),w=P[RT.i],o=P[RT.i-1]||w,last=RT.i==P.length-1,fin=last&&w.s=='rwy';
 if(!s.on){const nx=P[RT.i+1],cr=Math.atan2(w.x-o.x,o.z-w.z),d=Math.hypot(w.x-s.p.x,w.z-s.p.z),al=(w.x-s.p.x)*Math.sin(cr)-(w.z-s.p.z)*Math.cos(cr);if(nx){const c2=Math.atan2(nx.x-w.x,w.z-nx.z),tn=Math.min(2.2,Math.abs(wrap(c2-cr))),R=V*V/(9.81*Math.tan(Math.min(A.bl,25*D2R))),ld=clamp(R*Math.tan(tn/2),250,d>0?Math.min(9000,w.d-o.d||9000):9000)+V*2;if(d<ld||al<0&&d<14000||al<0&&RT.i==1)RT.i++}}
 if(!s.ap||s.on)return;
 if(A.nav){const cr=Math.atan2(w.x-o.x,o.z-w.z),xt=(s.p.x-o.x)*Math.cos(cr)+(s.p.z-o.z)*Math.sin(cr),dw=Math.atan2(w.x-s.p.x,s.p.z-w.z);let tr=cr-clamp(Math.atan(xt/(V*(fin?9:14))),-.75,.75);if(Math.abs(wrap(cr-s.hdg))>1.9&&!fin)tr=dw;const gt=Math.atan2(s.v.x,-s.v.z);A.hdg=wrap(tr+clamp(wrap(s.hdg-gt),-.5,.5))}
 if(A.vnav){const D=rtLeft(),E=P[P.length-1],ht=E.s=='rwy'?rwLoc(cfg.fp.arr,cfg.fp.arrR)?.el??EL:0,crz=(cfg.fp.crz||12000)*FT,tan=fin?.0524:.048;let pa=E.s=='rwy'?ht+15+Math.max(0,D)*tan:1e9;
  if(fin&&Math.abs(actP(s.p).u)<1500||RT.gs&&fin){RT.gs=1;A.alt=ht-400;const e=ht+14+s.a.H*.4+D*.0524-(s.p.y-s.a.H);A.vs=clamp(-V*.0524+e*.11,-9,2)}
  else{RT.gs=0;let t=Math.min(crz,pa);for(let i=RT.i;i<P.length;i++){const q=P[i];if(!q.alt)continue;const h=q.alt*FT;if((q.s=='sid')&&q.c<=0)t=Math.min(t,Math.max(h,s.p.y-s.a.H));if((q.s=='star'||q.s=='app')&&pa<crz){if(q.c>=0&&i==RT.i)t=Math.max(t,Math.min(h,crz));if(q.c<=0&&i==RT.i&&Math.hypot(q.x-s.p.x,q.z-s.p.z)*tan+h<s.p.y-s.a.H)t=Math.min(t,Math.max(h,pa*.0+h))}if(q.s=='sid')break}
   t=Math.max(t,ground(s.p.x,s.p.z)+450);A.alt=t+s.a.H;const down=pa<crz&&s.p.y-s.a.H>t+15;if(down){const e=t-(s.p.y-s.a.H);A.vs=clamp(-V*tan+e*.05,-14,-1.5)}else if(A.vs!=null&&A.vs<0)A.vs=null}
  if(!A.spm){const a=s.a,h=(s.p.y-s.a.H)/FT,near=E.s=='rwy'?D:1e9;let v=a.prop?a.cr:near<9500?a.vref+5:near<20000?a.vref+30:near<42000?Math.min(210,a.vmo||210):h<9800?Math.min(250,a.vmo):Math.min(a.vmo-25,290);A.spd=v*KT;if(!a.prop){const ov=s.ias/KT-v;if(s.v.y<-1&&ov>12&&s.ra>250)s.spl=A.asb=1;else if(A.asb&&(ov<4||s.ra<220||s.v.y>0))s.spl=A.asb=0}}
  if(fin&&D<32000&&!A.app){A.app=1;A.loc=A.gs=A.land=A.fl=A.rt=0}}}
// ---- ILS: Landekurs und Gleitweg fangen, Autoland mit Abfangen, Gaswegnahme und Ausrollen ----
const ILSD={"EDBC":{"26":[108.75,"ICOW"]},"EDDB":{"07":[110.7,"ISSE"],"25":[109.9,"ISSW"]},"EDDC":{"04":[110.5,"IDRE"],"22":[109.7,"IDRW"]},"EDDE":{"10":[108.3,"IERE"],"28":[109.9,"IERW"]},"EDDF":{"07C":[110.55,"IFCE"],"07L":[111.75,"IFNE"],"07R":[110.95,"IFSE"],"25C":[111.55,"IFCW"],"25L":[111.15,"IFSW"],"25R":[111.35,"IFNW"]},"EDDH":{"05":[110.5,"IHHE"],"15":[111.35,"IHHS"],"23":[111.5,"IHHW"],"33":[109.9,"IHHN"]},"EDDK":{"14L":[110.9,"IKES"],"24":[109.1,"IKOW"],"32R":[109.7,"IKEN"]},"EDDL":{"05L":[109.5,"IDNE"],"05R":[111.5,"IDSE"],"23L":[109.9,"IDSW"],"23R":[109.3,"IDNW"]},"EDDM":{"08L":[109.5,"IMNE"],"08R":[109.3,"IMSE"],"26L":[108.3,"IMSW"],"26R":[108.7,"IMNW"]},"EDDN":{"10":[111.3,"INUE"],"28":[109.1,"INUW"]},"EDDP":{"08L":[108.55,"ILNE"],"08R":[111.9,"ILSR"],"26L":[110.3,"ILSL"],"26R":[108.35,"ILNW"]},"EDDR":{"27":[108.7,"DSB"]},"EDDS":{"07":[110.9,"ISTE"],"25":[109.9,"ISTW"]},"EDDV":{"09L":[108.3,"IHNE"],"09R":[108.7,"IHSE"],"27L":[109.5,"IHSW"],"27R":[108.9,"IHNW"]},"EDDW":{"09":[110.3,"IBRE"],"27":[110.9,"IBRW"]},"EDFH":{"03":[109.3,"IHAE"],"21":[111.3,"IHAW"]},"EDHL":{"07":[111.7,"ILUE"],"25":[111.7,"ILUW"]},"ETNL":{"10":[108.55,"ILAE"],"28":[108.3,"ILAW"]},"KSFO":{"19L":[108.9,"ISIA"],"28L":[109.55,"ISFO"],"28R":[110.75,"IFNP"]}};
const ilsOf=(A=ACT)=>ILSD[A.ap]?.[A.n]||null,apOff=()=>{const A=sim.ap;sim.ap=null;if(A)A.gv=null,A.fl=A.rt=A.app=A.loc=A.gs=A.land=0,A.bk=null;const m=sim.mcp;if(m)m.gv=null,m.fl=m.rt=m.app=m.loc=m.gs=m.land=0,m.bk=null;audio.beep(3)};
let FLG=.9;function apprStep(dt){const A=sim.mcp,s=sim;if(A?.asb&&(!s.ap||!A.vnav||s.ra<250||s.on))s.spl=A.asb=0;if(!A||!A.app)return;const q=actP(s.p),d=q.v-ACT.td,V=Math.max(35,Math.hypot(s.v.x,s.v.z)),cr=ACT.a,a=s.a;
 if(s.on){if(!A.land){A.app=0;return}// Ausrollen auf der Mittellinie
  const v=s.v.length();A.gv=null;s.in.thr=0;s.in.x=0;const hd=wrap(cr-s.hdg),vr_=s.v.x*Math.cos(cr)+s.v.z*Math.sin(cr);A.ri=clamp((A.ri||0)*(v<30?1-dt*.5:1)-(q.u*.02+vr_*.06)*dt,-.5,.5);s.in.r=clamp(hd*2.6-clamp(q.u*.045+vr_*.16,-.5,.5)+A.ri,-1,1);A.ro=(A.ro||0)+dt;if(BK.n=='OFF'&&!BK.on)BK.n=s.k=='a388'||s.k[0]!='a'?'2':'MED';s.in.rv=A.ro>1.5&&v>36&&!a.prop?Math.min(.65,(s.in.rv||0)+dt*.5):Math.max(0,(s.in.rv||0)-dt*.5);if(a.prop)s.in.bp=.4;syncThr();if(v<.7||inp.held||Math.abs(inp.r)>.3||inp.b>.1){if(v<.7){s.in.brk=1;s.in.rv=0}apOff();RT.msg2='AUTOLAND COMPLETE'}return}
 if(!s.ap)return;const loc=Math.atan2(-q.u,q.v+ACT.l+100)/D2R,gsd=d>60?Math.atan2(s.p.y-a.H-ACT.el,d)/D2R-3:0;
 if(!A.loc&&d>300&&d<55000&&Math.abs(wrap(s.hdg-cr))<1.9){const vc=s.v.x*Math.cos(cr)+s.v.z*Math.sin(cr),lead=Math.abs(vc)*V/(9.81*.42)*.6;if(Math.abs(q.u)<Math.max(60,lead*.9)&&(Math.abs(loc)<6||Math.abs(q.u)<900)){A.loc=1;A.nav=0;audio.tick()}}
 if(A.loc){const gt=Math.atan2(s.v.x,-s.v.z),tr=cr-clamp(Math.atan(q.u/(V*9)),-.6,.6);A.hdg=wrap(tr+clamp(wrap(s.hdg-gt),-.45,.45))}
 const he=ACT.el+Math.max(0,d)*.05241-(s.p.y-a.H);
 if(A.loc&&!A.gs&&d>500&&Math.abs(q.u)<d*.06+120&&(Math.abs(gsd)<.22||gsd>0&&gsd<1.2&&s.v.y<-.5)){A.gs=1;A.vsp=A.vnav&&!A.spm;A.vnav=0;A.vs=null;audio.tick()}
 if(A.gs&&A.vsp&&!A.spm&&!A.fl){const w=(d<9500?a.vref+5:d<20000?a.vref+30:1e9)*KT;if(w<A.spd)A.spd=w}
 if(A.gs&&!A.spm&&!A.fl&&d<9500&&typeof WBD!='undefined'){/* über dem höchsten Landegewicht entsprechend schneller anfliegen */const u=(a.vref*Math.sqrt(Math.max(1,a.m/1000/WBD[s.k][3]))+5)*KT;if(A.spd<u)A.spd=u}
 if(A.gs){A.gv=clamp(-V*.0524+clamp(he,-60,60)*(a.fbw||a.prop?.1:.06)+(a.fbw||a.prop?0:.35*(-V*.0524-s.v.y)),-9.5,2);A.alt=s.p.y;{/* Höhe über der Bahn voraus, nicht über dem Vorland */const th=ACT.l-60,[x,z]=rwPt(ACT,0,Math.min(q.v,th));A.gz=q.v>th?s.p.y-a.H-s.ra:ground(x,z)}const r=s.p.y-a.H-A.gz,fh=a.prop?10:22;
  if(r<fh&&d<1200&&s.v.y<0||A.fl){if(!A.fl){A.fl=1;A.ri=A.ro=0;A.v0=clamp(-s.v.y,1.6,5.5)}A.land=1;{/* Abfangbogen rechnet sim.vertical() im Physiktakt */A.gv=-.5}if(r<(a.prop?4:s.pitch>.1?4:6.5))A.rt=1;if(r<(a.m>2e5?5.5:4)){/* erst kurz vor dem Aufsetzen geradedrehen; gegen die Abdrift hängt die Luvfläche leicht */A.hdg=cr;const w=s.v.x*Math.cos(cr)+s.v.z*Math.sin(cr);A.bk=clamp(-(q.u*.012+w*.06)-(s.beta||0)*.5,-.075,.075);s.in.r=clamp(wrap(cr-s.hdg)*1.9,-.7,.7)}}}
 else if(!A.gs)A.gv=null}
// ---- Stellplatz und Pushback ----
const STX={};// zusätzliche Plätze aus OpenStreetMap
const standsOf=(k,all)=>{globalThis.stFix?.(k);const l=(NAV?.st[k]||[]).concat(STX[k]||[]);return all?l:l.filter(s=>!s.bad)};
async function osmStands(k){if(STX[k]||!DE&&k!='KSFO')return;STX[k]=[];const key='osmst_'+k;let j=null;try{const c=JSON.parse(localStorage.getItem(key)||'null');if(c&&Date.now()-c.t<30*864e5)j=c.d}catch{}
 if(!j){
  try{const e=(await OSM.area(k)).s,G=e.filter(o=>o.tags.aeroway=='gate'&&o.lat!=null),m=(p,q)=>GEO.dist(p,q);j=[];
   for(const o of e){if(o.tags.aeroway!='parking_position')continue;const g=o.geometry?.filter(Boolean),n=(o.tags.ref||o.tags.name||'').slice(0,14);let p=null,h=null;if(g?.length>1){let A=[g[0].lat,g[0].lon],B=[g[g.length-1].lat,g[g.length-1].lon];const nr=p=>Math.min(1e9,...G.map(q=>m(p,[q.lat,q.lon])));if(nr(A)<nr(B)-3)[A,B]=[B,A];h=GEO.brg(A,B);const L=m(A,B),t=Math.min(18,L*.6)/Math.max(L,1);p=[B[0]+(A[0]-B[0])*t,B[1]+(A[1]-B[1])*t]}else if(o.lat!=null){p=[o.lat,o.lon];let b=1e9;for(const q of G){const d=m(p,[q.lat,q.lon]);if(d<b&&d<90&&d>4){b=d;h=GEO.brg(p,[q.lat,q.lon])}}}if(p)j.push([n||'?',+p[0].toFixed(6),+p[1].toFixed(6),h==null?-1:Math.round((h/D2R+360)%360),25,0])}
   try{localStorage.setItem(key,JSON.stringify({t:Date.now(),d:j}))}catch{}}catch(e){bLog('Stellplätze OSM: '+e.message);return}}
 const base=NAV.st[k]||[],add=[],cnt={};for(const q of j){let nb=null,bd=1e9;for(const o of base){const d=GEO.dist([o[1],o[2]],[q[1],q[2]]);if(d<bd){bd=d;nb=o}}if(bd<22){if(q[0]!='?'&&!base.some(o=>o!==nb&&o[0]==q[0]))nb[0]=q[0];continue}if(q[3]<0)q[3]=nb?nb[3]:0;let n=q[0]=='?'?'Stand':q[0];if(base.some(o=>o[0]==n)||cnt[n]){let i=2;while(cnt[n+' ('+i+')']||base.some(o=>o[0]==n+' ('+i+')'))i++;n+=' ('+i+')'}cnt[n]=1;add.push([n,...q.slice(1)])}
 STX[k]=add;bLog('Stellplätze '+k+': '+base.length+' + '+add.length+' aus OpenStreetMap');globalThis.standsChanged?.()}
const gateOf=()=>{const g=cfg.gate?.ap==AP_&&standsOf(AP_).find(s=>s[0]==cfg.gate.n);return g||cfg.gate?.ap==AP_&&cfg.gate.s||standsOf(AP_).find(s=>s[5]==0&&s[4]>17)||standsOf(AP_)[0]||null};
let gateP=null;
function placeGate(){const g=stPick(gateOf(),sim.k);if(!g)return 0;const[x,z]=stPos(g,sim.k),h=wrap(g[3]*D2R-INF.crs);sim.fl=sim.flp=0;sim.place(x,ground(x,z),z,h,0);sim.in.brk=1;gateP={x,z,h,n:g[0],q:g};traffic.hide(x,z,sim.a.b*.5+24);if(typeof fleet!='undefined')for(const o of fleet.PK)if(stBack(o.x,o.z,fleet.TY[o.k].b))o.hid=true;return 1}
const PB={on:0,d:0};
function pushStep(dt){const s=sim;if(!PB.on)return;if(!s.on||s.in.thr>.2){PB.on=0;return}const v=Math.min(PB.sp||1.7,(PB.v=(PB.v||0)+dt*.5)),f=s._f;s.in.brk=0;s.v.x=-f.x*v;s.v.z=-f.z*v;s.w.x*=.9;s.w.z*=.9;s.w.y=-clamp(s.in.r*1.4+s.in.x,-1,1)*v*(PB.h1!=null?.015:.05)+GOP.yaw(dt,v);PB.d+=v*dt;if(PB.d>(PB.mx||140)||PB.h1!=null&&PB.d>PB.s0+5&&Math.abs(wrap(PB.h1-s.hdg))<.012&&(PB.e=(PB.e||0)+v*dt)>s.a.L*.25)pushEnd()}
function pushEnd(){PB.on=0;PB.v=0;PB.e=0;PB.end=1;sim.v.set(0,sim.v.y,0);sim.in.brk=1}
