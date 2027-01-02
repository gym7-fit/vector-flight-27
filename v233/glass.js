'use strict';
// Regen auf den Scheiben und Wischer. Tropfen und Wasserlinien sitzen fest auf den echten Scheibenebenen (Cockpit, Kabine), nicht auf dem Bildschirm; gerechnet wird in gfx.js (cpM)
const WPR=(()=>{const HZ={OFF:0,PARK:0,INT:1.33,SLOW:1.1,FAST:1.8,LOW:1.33,HIGH:2.08},/* Doppelhübe je Sekunde; 747-400: 160 und 250 Hübe je Minute */
 MD={a:['OFF','SLOW','FAST'],b:['PARK','INT','LOW','HIGH'],7:['OFF','INT','LOW','HIGH'],4:['OFF','LOW','HIGH'],c:null},
 // linke Front- und Seitenscheibe: Normale in Flugzeugachsen und Abstand vom Auge (aus den Cockpitmodellen gemessen), Drehpunkt [x, y zum Auge], Armwinkel Ruhe und außen, Wischerlänge
 A3={F:[-.377,.674,-.636,.321],S:[-.691,.616,-.379,.311],p:[.40,-.34],t:[68,7],l:[.16,.80]},B7={F:[-.388,.606,-.695,.483],S:[-.854,.445,-.269,.374],p:[.34,-.17],t:[2,68],l:[.1,.5]},
 GL={a320:A3,a20n:A3,a21n:A3,b738:B7,b38m:B7,b744:{F:[-.36,.76,-.54,.24],S:[-.751,.581,-.313,.249],p:[.42,-.42],t:[4,68],l:[.16,.92]},b789:{F:[-.36,.686,-.632,.475],S:[-.658,.599,-.457,.392],p:[.40,-.38],t:[70,8],l:[.18,.96]},a388:{F:[-.391,.644,-.657,.356],S:[-.641,.666,-.381,.319],p:[.38,-.37],t:[68,8],l:[.17,.90]},c172:{F:[0,.52,-.854,.42],S:[-.97,.1,-.05,.33]}};
 const W={m:0,ph:[0,0],dw:[99,99],w:0,dry:0,ms:0,w0:0,
  modes:()=>MD[famOf(sim.k)],
  set(i){const l=W.modes();if(!l)return;W.m=clamp(i,0,l.length-1);W.dry=W.ms=0;if(!$('lit').hidden)litUI()},
  reset(){W.m=0;W.ph=[0,0];W.dw=[99,99];W.w=WX.rain},
  ui(){const l=W.modes();return l?`<div class="wp"><span>WIPER</span>${l.map((n,i)=>`<button data-w="${i}" aria-pressed="${W.m==i}">${n}</button>`).join('')}</div>`:''},
  upd(dt,run){const s=sim,V=s.ias/KT,tg=s.p.y<WX.base?WX.rain:0;W.w+=(tg-W.w)*Math.min(1,dt*(tg>W.w?.45:.03+V*.0009));if(W.w<.004&&!tg)W.w=0;const u=cpM.uniforms,l=W.modes(),nm=l?.[W.m]||'OFF',hz=run?s.pow===0?0:HZ[nm]:0;
   W.ev=0;if(l)for(const i of[0,1]){const p=W.ph[i],go=hz>0||p>0&&run&&s.pow!==0;if(!go){if(run)W.dw[i]+=dt;continue}if(p==0&&nm=='INT'&&W.dw[i]<6){W.dw[i]+=dt;continue}let q=p+dt*(hz||1.1)*(i?.985:1)*6.28318;if(!i&&(p==0||p<Math.PI&&q>=Math.PI))W.ev=1;if(q>=6.28318){if(!i)W.ev=2;W.dw[i]=0;q=hz&&nm!='INT'?q-6.28318:0}W.ph[i]=q}
   W.on=l&&(W.ph[0]>0||hz>0&&nm!='INT')?1:0;if(W.on&&W.w<.03){W.dry+=dt;if(W.dry>1.6&&!W.ms){W.ms=1;tMsg('WIPERS ON DRY WINDSHIELD · switch off to avoid scratches')}}else if(W.w>.05)W.dry=0;
   // Uhren der Tropfen: Nachwachsen mit der Regenmenge, Abfließen mit der Schwerkraft, Strähnen mit dem Fahrtwind
   u.gT.value.x=(u.gT.value.x+dt*(.25+W.w*1.6))%4096;W.dt=dt;u.gT.value.y+=dt*(.02+.05*W.w+V*.0016);u.gT.value.z+=dt*(.04+V*.0022+V*V*1.1e-5);u.gT.value.w=(u.gT.value.w+dt)%4096},
  // Scheibenebenen und Blickrichtung für den Shader
  glass(){const u=cpM.uniforms,s=sim,j=!s.a.prop,cab=view==2&&j,in_=mode=='fly'&&(view==1||view==2),G=GL[s.k],A=model.userData.A;u.gN.value=0;if(!in_||!A)return;const wp=view==1&&j;u.rn.value=clamp(W.w,0,1);if(!wp&&W.w<=0)return;
   q_.copy(s.q).invert();m_.makeRotationFromQuaternion(r_.copy(q_).multiply(camera.quaternion));u.gC.value.setFromMatrix4(m_);e_.copy(camera.position).sub(s.p).applyQuaternion(q_);const P=u.gP.value,F=u.gF.value;
   if(cab){const C=CB[s.k],sd=e_.x<0?-1:1,x=Math.sqrt(C.R*C.R-C.yc*C.yc)+.108;P[0].set(sd,0,0,Math.max(.05,x-Math.abs(e_.x)));P[1].set(-sd,0,0,Math.max(.05,x+Math.abs(e_.x)));P[2].copy(P[0]);P[3].copy(P[1])}
   else{const E=view==1?A.eye:A.seat;for(const k of[0,1]){const g=k?G.S:G.F,D=g[3]+(j?2*g[0]*E[0]:k?.36:0),dx=e_.x-E[0],dy=e_.y-E[1],dz=e_.z-E[2];P[k].set(g[0],g[1],g[2],g[3]-(g[0]*dx+g[1]*dy+g[2]*dz));P[k+2].set(-g[0],g[1],g[2],D-(-g[0]*dx+g[1]*dy+g[2]*dz))}}
   // Fahrtwind entlang der Scheibe: vorn nach oben und außen, seitlich nach hinten
   // Fließrichtung: Schwerkraft samt Quer- und Längsneigung und Beschleunigung gegen den Staudruck des Fahrtwinds, mit Böen; sie dreht stetig von senkrecht nach hinten
   const Vk=clamp(s.ias/KT,0,400),tm=U.time.value;W.ax=(W.ax||0)+(clamp(((s.ias-(W.v0??s.ias))/Math.max(W.dt||.016,.005))/9.81,-.6,.6)-(W.ax||0))*.04;W.v0=s.ias;g_.set(0,-1,0).applyQuaternion(q_);g_.z+=W.ax;const gu=1+.16*Math.sin(tm*.9)+.11*Math.sin(tm*2.3+1.7),pw=Math.pow(Vk*gu/62,2);
   for(let i=0;i<4;i++){n_.set(P[i].x,P[i].y,P[i].z);f_.copy(g_).addScaledVector(n_,-n_.dot(g_));w_.set(0,cab?-.06:i%2?-.03:.35,1).addScaledVector(n_,-.0).addScaledVector(n_,-n_.dot(w_)).normalize();f_.addScaledVector(w_,pw).normalize();/* Richtung rastet ein: erst ab 16° Abweichung wird in 1,6 s auf die neue übergeblendet, die Bahnen selbst drehen sich nie */
    const H=u.gH.value[i],B=u.gB.value;if(W.fr!==s||W.fv!==view+s.k||F[i].lengthSq()<.5){F[i].copy(f_);H.copy(f_);B[i]=0}else if(B[i]>0){B[i]+=(W.dt||.016)/1.6;if(B[i]>=1){F[i].copy(H);B[i]=0}}else if(F[i].dot(f_)<.961){H.copy(f_);B[i]=.001}}W.fr=s;W.fv=view+s.k;{const E=cab?ZE:view==1?A.eye:A.seat;u.gE.value.set(e_.x-E[0],e_.y-E[1],e_.z-E[2]);if(cab)u.gE.value.copy(e_)}
   // Auftreffende Menge: nimmt mit der Fahrt erst zu, bei hoher Fahrt bläst der Wind die Seitenscheiben fast frei; dazu Schauerschwankung
   const sw=1+.22*Math.sin(tm*.31)+.14*Math.sin(tm*.83+2),im=cab?.62+.5*sst(15,95,Vk)-.62*sst(150,290,Vk):.72+.55*sst(10,130,Vk)-.35*sst(200,330,Vk);u.rn.value=clamp(W.w*im*sw,0,1);
   u.gA.value=clamp(s.ias/KT,0,400);u.gN.value=wp?1:2;u.gZ.value=cab?1:0;
   if(wp){u.sH.value=U.sHor.value;for(const k of[0,1]){const i=k*2;n_.set(P[i].x,P[i].y,P[i].z);const o=k?1:-1;f_.set(n_.z*o,0,-n_.x*o).normalize();if(f_.x*o<0)f_.negate();u.gU.value[k].copy(f_);f_.set(0,1,0).addScaledVector(n_,-n_.y).normalize();u.gV.value[k].copy(f_);const px=(k?-(G.p[0]+A.eye[0])-A.eye[0]:G.p[0])-(e_.x-A.eye[0]),py=G.p[1]-(e_.y-A.eye[1]);u.gO.value[k].set(px,py,(P[i].w-n_.x*px-n_.y*py)/n_.z);u.gW.value[k].set(W.ph[k],((HZ[W.modes()[W.m]]||1.1)*6.28318),Math.min(W.dw[k],99),0)}
    u.gL.value.set(G.t[0]*D2R,G.t[1]*D2R,G.l[0],G.l[1])}},
  // Klang aus Aufnahmen (conv/wiper.py): je Hub ein Sample mit Wischen und Anschlag, darunter der Elektromotor; unter Last fällt die Drehzahl leicht
  snd(one,set,ck){const r=W.on?Math.abs(Math.sin(W.ph[0])):0,hz=HZ[W.modes()?.[W.m]]||1.1,fs=hz>1.5;L_+=((W.on&&ck?1:0)-L_)*.14;set('wpM',L_>.01?(.085+.035*r)*L_:0,(.55+.45*L_)*(1.03-.06*r)*(fs?1.32:1));if(W.ev&&ck&&W.on){const d=W.w<.03,i=W.ev==1&&W.ph[0]>=Math.PI?1:0;one('wip_'+(d?'d':'w')+(fs?'f':'s')+i,(d?.5:.42)*(.94+Math.random()*.12),'ckp',hz/(fs?1.9:1.15)*(.985+Math.random()*.03))}W.ev=0}};
 let L_=0;const ZE=[0,0,0],q_=new THREE.Quaternion,r_=new THREE.Quaternion,m_=new THREE.Matrix4,e_=V3(),n_=V3(),f_=V3(),g_=V3(),w_=V3();
 Object.defineProperty(W,'GL',{value:GL});return W})();
document.getElementById('lit').addEventListener('click',e=>{const b=e.target.closest('button[data-w]');if(!b)return;WPR.set(+b.dataset.w);audio.tick();touchNow()});
addEventListener('keydown',e=>{if(mode!='fly'||paused||e.repeat||e.ctrlKey||e.metaKey||e.key.toLowerCase()!='v'||!WPR.modes()||isFree())return;WPR.set((WPR.m+1)%WPR.modes().length);audio.tick();tMsg('WIPER · '+WPR.modes()[WPR.m])});
