'use strict';
// Außen- und Innenbeleuchtung: Einbauorte, Schaltung, Lichtkegel, Wirkung auf Zelle, Wolken und Kabine
const ext=(()=>{const DEF={nav:1,bea:1,str:1,lan:1,taxi:1,turn:1,logo:1,wing:0,whl:0,cab:1,pan:1},
 // Einbauorte aus den Quellmodellen (x hinten, y rechts, z oben): nav/str Flügelspitze, tn/ts Heck, bt/bb Zusammenstoßlicht oben/unten, tx Bugrad, to zweiter Bugscheinwerfer, tf Abbiegelichter
 RP={b789:{nav:[12.6,29.2,3.72],str:[13.3,29.5,3.78],tn:[33.5,0,2.3],ts:[33.5,0,2.42],bt:[-1.5,0,4.62],bb:[-10.3,0,-1.85],lan:[[-7.0,3.35,.4]],tx:[-24.6,.18,-2.1],tx2:1,tf:[-6.95,2.98,.42],wl:[-12,2.95,1.6],lg:[29.05,4.7,2.72]},a320:{nav:[1.54,16.4,1.1],str:[2.31,17.05,1.24],tn:[18.8,.05,.67],ts:[18.8,-.05,.67],bt:[-3.586,0,1.97],bb:[-3.97,0,-2.5],lan:[[-2.08,2.22,-1.69]],tx:[-13.46,.2,-2.29],to:[-13.51,-.19,-2.31],tf:[-13.5,.21,-2.84],wl:[-9.99,1.98,-.2]},
  get a20n(){return this.a320},get a21n(){const q=JSON.parse(JSON.stringify(this.a320));for(const k of['tn','ts'])q[k][0]+=2.81;for(const k of['tx','to','tf'])q[k][0]-=4.296;q.wl[0]-=1.5;return q},
  b738:{nav:[3.6,17.03,1.06],str:[3.68,17.06,1.06],tn:[18.62,0,1.98],ts:[18.63,0,2.06],bt:[0,0,2.57],bb:[0,0,-1.5],lan:[[-4.9,2.14,-.51],[-2.9,1.25,-1.52]],tx:[-15.78,0,-1.6],tf:[-4.75,2.34,-.5],wl:[-7.4,1.9,.55]},
  b38m:{nav:[4.66,16.82,.93],str:[5.22,17.19,.89],tn:[18.9,0,2.0],ts:[18.9,0,2.08],bt:[-1.97,0,2.52],bb:[.4,0,-1.88],lan:[[-3.45,2.28,-.54]],tx:[-13.9,0,-1.85],tf:[-3.3,2.5,-.53],wl:[-6.3,1.9,.6],lg:[20.46,3.6,1.89]},
  b744:{nav:[16.75,32,1.35],str:[18.6,32.2,1.35],tn:[38.62,0,2.4],ts:[38.65,0,2.55],bt:[-15.75,0,5.2],bb:[-5.6,0,-3.2],lan:[[-7.5,4.9,-1],[-6.5,6,-1]],tx:[-22,.22,-2.65],tx2:1,tf:[-22.35,.19,-3.22],wl:[-13.2,3.35,.6],lg:[36.94,8.72,3.61]}},
 // Orte in Simulatorachsen: x rechts, y oben, z hinten. lan Landescheinwerfer, wl Flügelbeobachtung, lg Leitwerksstrahler, fin angestrahlter Punkt
 L={a20n:{lan:[[3.35,-1.25,-1.2]],wl:[2.05,.1,-6.2],lg:[3.1,1.75,18.3],fin:[0,6.6,17.4],led:1},a21n:{lan:[[3.35,-1.25,-1.2]],wl:[2.05,.1,-6.2],lg:[3.1,1.75,21.1],fin:[0,6.6,20.2],led:1},b789:{lan:[[3.35,-.9,-7.2]],wl:[3,.3,-12],lg:[4.7,1.5,28.8],fin:[0,9.5,29],led:1},a320:{lan:[[3.35,-1.25,-1.2]],wl:[2.05,.1,-6.2],lg:[3.1,1.75,18.3],fin:[0,6.6,17.4],led:0},b738:{lan:[[2.42,-1.02,-3.75]],wl:[1.95,.2,-6.6],lg:[2.7,1.45,18.4],fin:[0,6.2,17.6],led:0},b38m:{lan:[[2.44,-1.02,-4.15]],wl:[1.95,.2,-6.9],lg:[2.7,1.45,18.7],fin:[0,6.3,18],led:1},b744:{lan:[[3.9,-1.5,-9.4],[4.7,-1.45,-8.6]],wl:[3.35,.2,-14],lg:[4.2,2.4,31.5],fin:[0,9.5,32],led:0},a388:{lan:[[4.3,-2.2,-9.3],[5.3,-2.1,-8.4]],wl:[3.6,-.6,-15],lg:[5,3.4,31],fin:[0,12,31],led:1},c172:{lan:[[-3.1,.98,-.55]],led:0}};
 const cone=new THREE.ShaderMaterial({uniforms:{k:{value:0},c:{value:new THREE.Color}},transparent:true,depthWrite:false,side:2,blending:THREE.AdditiveBlending,vertexShader:'varying float h;varying vec3 n,v;void main(){h=uv.y;vec4 m=modelViewMatrix*vec4(position,1.);v=normalize(-m.xyz);n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*m;}',fragmentShader:'uniform float k;uniform vec3 c;varying float h;varying vec3 n,v;void main(){float e=abs(dot(normalize(n),v));gl_FragColor=vec4(c*k*pow(clamp(h,1e-4,1.),2.6)*e*e,1.);}'});
 const lt=()=>cfg.lt??=({...DEF,auto:1}),V=V3(),Vq=new THREE.Quaternion;let P=null,fl=0;
 // Automatik schaltet wie eine Besatzung nach Checkliste
 const want=s=>{const l=lt();if(s.S&&!s.pow)return{...l,nav:0,bea:0,str:0,lan:0,taxi:0,turn:0,logo:0,wing:0,whl:0};if(!l.auto)return l;const dark=U.night.value>.05,low=s.p.y<3050,rw=s.on&&inRwy(s.p.x,s.p.z,2);return{...l,nav:1,bea:!s.E||s.E.some(e=>e.x>.02)||PB.on||SY.au?1:0,str:!s.on||rw?1:0,lan:!s.on&&low||rw&&s.in.thr>.25?1:0,taxi:s.on&&(s.in.brk||s.E&&!s.E.every(e=>e.st==2))?0:rw&&s.in.thr>.25||!s.on&&s.gp>.6?2:s.on?1:0,turn:s.on&&!s.in.brk&&s.v.length()<20&&(!s.E||s.E.every(e=>e.st==2))?1:0,logo:dark&&(low||s.on)?1:0,wing:0,whl:0}};
 const S_=(tex,c)=>new THREE.Sprite(new THREE.SpriteMaterial({map:tex,color:c,blending:THREE.AdditiveBlending,depthWrite:false,fog:false}));
 let flare;const fT=()=>flare??=canvasTex(256,256,c=>{const g=c.createRadialGradient(128,128,0,128,128,128);g.addColorStop(0,'#fff');g.addColorStop(.035,'rgba(255,255,255,.95)');g.addColorStop(.09,'rgba(255,255,255,.32)');g.addColorStop(.28,'rgba(255,255,255,.08)');g.addColorStop(.6,'rgba(255,255,255,.018)');g.addColorStop(1,'rgba(255,255,255,0)');c.fillStyle=g;c.fillRect(0,0,256,256);c.globalCompositeOperation='lighter';for(let i=0;i<14;i++){const a=i/14*Math.PI*2+.2*Math.sin(i*7),r=70+45*Math.abs(Math.sin(i*3.7));c.strokeStyle='rgba(255,255,255,.05)';c.lineWidth=1.6;c.beginPath();c.moveTo(128,128);c.lineTo(128+Math.cos(a)*r,128+Math.sin(a)*r);c.stroke()}});
 return{lt,want,DEF,
 build(A,root,k,ex,pt){const D=L[k],t=k=='b38m'?[17.2,.42,4.6]:ex.tip,a=AC[k],N=[],add=(id,p,c,o={})=>{const s=S_(o.dir||id!='nav'?fT():glowT(),c);s.position.set(...p);root.add(s);N.push({s,id,p:[...p],w:Math.abs(p[0])>t[0]*.8?(p[0]>0?1:-1):0,...o})};
  const white=D.led?0xeaf2ff:0xffe9c8;
  if(k=='c172'){add('nav',[-t[0],t[1],t[2]],0xff2a18,{col:[1,.08,.04]});add('nav',[t[0],t[1],t[2]],0x22ff55,{col:[.05,1,.25]});add('str',[-t[0],t[1],t[2]+.1],0xffffff,{k:2});add('str',[t[0],t[1],t[2]+.1],0xffffff,{k:2});add('bea',pt([5.45,0,1.42]),0xff2010,{k:1.6});add('lan',D.lan[0],white,{dir:[0,-.08,-1],k:3})}
  else{const zt=ex.z[1]-.35,yt=(ex.top+ex.bot)/2+.9,Q=RP[k]||{},at=(v,d,m=1)=>v?pt([v[0],v[1]*m,v[2]]):[d[0]*m,d[1],d[2]],two=f=>{f(-1);f(1)};
   // Positionslichter vorn an der Flügelspitze, Blitzer daneben und am Heck
   two(m=>add('nav',at(Q.nav,[t[0],t[1],t[2]-.25],m),m<0?0xff2a18:0x22ff55,{vis:[.75*m,0,-.66,-.35],col:m<0?[1,.06,.03]:[.04,1,.22]}));add('nav',at(Q.tn,[0,yt,zt]),0xffffff,{vis:[0,0,1,.2],k:.8});
   two(m=>add('str',at(Q.str,[t[0],t[1]+.02,t[2]+.15],m),0xffffff,{k:2.6}));add('str',at(Q.ts,[0,yt+.05,zt]),0xffffff,{k:2});
   add('bea',at(Q.bt,[0,ex.top+.1,0]),0xff2412,{k:1.8});add('bea',at(Q.bb,[0,ex.bot-.1,-3]),0xff2412,{k:1.8});
   if(Q.lan)D.lan=Q.lan.map(v=>pt(v));if(Q.wl)D.wl=pt(Q.wl);if(Q.lg)D.lg=pt(Q.lg);
   for(const q of D.lan)two(m=>add('lan',[m*q[0],q[1],q[2]],white,{dir:[m*.03,-.1,-1],k:4.2}));
   const nq=a.nz-.35,ab=k[0]=='a',ny=-a.H+(a.b>50?2.1:1.35);two(m=>add('turn',ab||k=='b744'?at(Q.tf,[.21,ny-.5,nq],m):at(Q.tf,[D.lan[0][0]+.22,D.lan[0][1],D.lan[0][2]+.12],m),white,{dir:[m*.62,-.1,-.78],k:2.6,gear:ab||k=='b744'?1:0}));
   add('taxi',at(Q.tx,[ab?.18:0,ny,nq]),white,{dir:[0,-.07,-1],k:3.4,gear:1});if(Q.tx2)add('taxi',at(Q.tx,0,-1),white,{dir:[0,-.07,-1],k:3.4,gear:1});if(ab)add('to',at(Q.to,[-.18,ny+.2,nq]),white,{dir:[0,-.09,-1],k:3.8,gear:1});
   two(m=>add('wing',[m*D.wl[0],D.wl[1],D.wl[2]],white,{dir:[m*.5,.02,.86],k:1.2}));if(D.lg)two(m=>add('logo',[m*D.lg[0],D.lg[1],D.lg[2]],white,{dir:[-m*.35,.75,.3],k:.9}));
   if(!ab)two(m=>add('whl',[m*a.tr*.45,ex.bot+.5,a.mz-.4],white,{dir:[m*.4,-1,0],k:1.2,gear:1}))}
  A.lamps=N;A.D=D;A.tip=t;
  A.beam=k=='c172'?null:[-1,1].map(m=>{const g=new THREE.CylinderGeometry(.16,5.2,46,28,1,true).translate(0,-23,0),b=new THREE.Mesh(g,cone);b.position.set(m*D.lan[0][0],D.lan[0][1],D.lan[0][2]);b.rotation.x=Math.PI/2+.1;b.rotation.z=0;b.visible=false;b.frustumCulled=false;root.add(b);return b})},
 anim(A,s,t,night){if(!A.lamps)return;const w=want(s),W=lt(),q=A.q,q2=A.q2,cp=camera.position,sc=A.scl;Vq.copy(s.q).invert();const dp=V.copy(cp).sub(s.p),far=dp.length();dp.applyQuaternion(Vq);const cx=dp.x,cy=dp.y,cz=dp.z;
  // LED-Blitzer zünden doppelt, Zusammenstoßlicht einmal je Sekunde
  const c=t%1.15,st=w.str&&(c<.045||c>.13&&c<.175)?1:0,b=(t%1.05),be=w.bea?(A.D.led?(b<.11?1:0):Math.pow(Math.max(0,1-Math.abs(b-.12)/.12),1.4)):0,dim=clamp(EXPO,.05,2.4);
  for(const n of A.lamps){let v=n.id=='str'?st:n.id=='bea'?be:n.id=='to'?(w.taxi>1?1:0):w[n.id]?1:0;if(n.gear)v*=sst(.9,1,s.gp);const S=n.s;if(n.w)fxPt(A,n.p[0],n.p[1],n.p[2],S.position);
   const dx=cx-S.position.x,dy=cy-S.position.y,dz=cz-S.position.z,d=Math.hypot(dx,dy,dz)||1;let k=(n.k||1)*sc*(.42+night*.75)*(n.id=='nav'?.8:1.5);
   if(n.vis)v*=sst(n.vis[3]-.12,n.vis[3]+.12,(dx*n.vis[0]+dy*n.vis[1]+dz*n.vis[2])/d);
   if(n.dir){const l=Math.hypot(...n.dir),m=Math.max(0,(dx*n.dir[0]+dy*n.dir[1]+dz*n.dir[2])/d/l),z=.16*m*m+.5*Math.pow(m,10)+1.1*Math.pow(m,160);v*=z;k=(n.k||1)*sc*(.55+1.9*Math.pow(m,40))*(.7+night*.6)}
   S.visible=v>.004;if(!S.visible)continue;S.material.opacity=Math.min(1,v*(n.dir?1.4:1));const mn=n.id=='str'||n.dir?.011:.0065;S.scale.setScalar(Math.max(k,d*mn*(n.dir?Math.min(1,v*2+.25):1)*(.5+night*.5)))}
  // Lichtquellen für die Zelle
  const on=night>.03||cloudD>.05?1:0,P=LV.bP.value,C=LV.bC.value,D=LV.bD.value;LV.bN.value=on;let i=0;const put=(p,r,col,g,dir,cos)=>{if(i>11)return;P[i].set(p[0],p[1],p[2],r);C[i].set(col[0]*g,col[1]*g,col[2]*g);dir?D[i].set(dir[0],dir[1],dir[2],cos):D[i].set(0,0,0,-2);i++};
  if(on&&A.D.fin){const g=clamp(night*1.2,.0,1),T=A.tip,yl=fxPt(A,-T[0],T[1],T[2],V).y,yr=fxPt(A,T[0],T[1],T[2],V).y,wh=A.D.led?[.93,.97,1]:[1,.9,.72];
   if(w.nav){put([-T[0]-.1,yl+.1,T[2]-.3],5,[1,.05,.03],.10*g);put([T[0]+.1,yr+.1,T[2]-.3],5,[.03,1,.2],.08*g)}
   if(st){put([-T[0]-.15,yl+.25,T[2]],22,[1,1,1],6*g);put([T[0]+.15,yr+.25,T[2]],22,[1,1,1],6*g);const z=A.h.ex.z[1];put([0,1.4,z+.4],20,[1,1,1],5*g)}
   if(be>.02){put([0,A.h.ex.top+.35,0],24,[1,.07,.03],2.6*be*g);put([0,A.h.ex.bot-.4,-3],24,[1,.07,.03],2.6*be*g)}
   const aim=(a,b)=>{const d=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],l=Math.hypot(...d);return d.map(v=>v/l)};
   if(w.logo)for(const m of [-1,1]){const a=[m*A.D.lg[0],A.D.lg[1],A.D.lg[2]];put(a,16,wh,3.4*g,aim(a,A.D.fin),.72)}
   if(w.wing)for(const m of [-1,1]){const a=[m*A.D.wl[0],A.D.wl[1],A.D.wl[2]];put(a,34,wh,9*g,aim(a,[m*A.tip[0]*.62,.1,A.tip[2]*.6]),.88)}}
  for(;i<12;i++)P[i].w=0;
  // Lichtkegel in Dunst, Wolke und Regen
  if(A.beam){const h=Math.max(cloudD*1.2,WX.rain*.35*(s.p.y<WX.base?1:.2),sst(12,2,WX.vis)*.6),k=w.lan*night*h*.32;cone.uniforms.k.value=k/dim;cone.uniforms.c.value.set(A.D.led?0xdfeaff:0xffe6c2);for(const b of A.beam)b.visible=k>.003}
  // Blitze hellen die Wolke und die Kabine auf
  const f=on?(st*1+be*.0):0;fl=f;cabU.fl.value.setRGB((st*.05+be*.035)*night,(st*.053+be*.003)*night,(st*.06+be*.0015)*night).multiplyScalar(.9/dim);if(cloudD>.05&&night>.1&&st)U.flash.value=Math.max(U.flash.value,cloudD*.05);A.stb=st;A.bea_=be;
  // Bodenscheinwerfer
  const g=s.gp>.5,LA=w.lan,TA=w.taxi&&g?1:0;ext.ground=(LA?1:0)+(TA?.17:0);ext.led=A.D.led;ext.taxi=TA&&!LA;LV.pl.value=[.15,1,2.1][W.pan];
  const cm=[[.0,[1,1,1]],[1,[1,1,1]],[.2,A.D.led?[.42,.55,1.25]:[1.15,.86,.55]]][W.cab];ext.cab=cm[0];cabU.ct.value.setRGB(...cm[1])},
 // Kabine: Grundhelligkeit je Schalterstellung; bei Tag kommt das meiste Licht durch die Fenster
 cabin(n){if(sim?.S&&!sim.pow)return lerp(.45,.006,n);return ext.cab===undefined?1:ext.cab>.5?1:lerp(.55,ext.cab<.05?.035:.2,n)}}})();
