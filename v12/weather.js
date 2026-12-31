'use strict';
// Wetter: ein Zustand steuert Himmel, Wolken, Wind, Sicht, Regen und die Luftkräfte am Flugzeug
const WX0={hour:15,cover:.32,inst:.35,temp:19,dew:10,wdir:300,wspd:9,gust:.25,vis:55,rain:0,storm:0};
const WXP={klar:{n:'Klar',cover:.06,inst:.15,temp:21,dew:7,wspd:6,gust:.1,vis:80,rain:0,storm:0},heiter:{n:'Heiter',cover:.32,inst:.35,temp:19,dew:10,wspd:9,gust:.25,vis:55,rain:0,storm:0},quellwolken:{n:'Quellwolken',cover:.5,inst:.62,temp:22,dew:13,wspd:12,gust:.45,vis:45,rain:0,storm:0},bedeckt:{n:'Bedeckt',cover:.95,inst:.12,temp:13,dew:8,wspd:10,gust:.25,vis:22,rain:.1,storm:0},regen:{n:'Regen',cover:.98,inst:.3,temp:12,dew:9.4,wspd:17,gust:.5,vis:9,rain:.65,storm:0},gewitter:{n:'Gewitter',cover:.72,inst:1,temp:24,dew:17,wspd:22,gust:.9,vis:16,rain:.8,storm:1},nebel:{n:'Nebel',cover:.98,inst:0,temp:11,dew:10,wspd:3,gust:0,vis:2.2,rain:0,storm:0}};
const WX={...WX0,off:[0,0],evo:0,flash:0,
 // Wolkenuntergrenze aus Temperatur und Taupunkt (Hebungskondensationsniveau, 125 m je Grad)
 get base(){return clamp(125*(this.temp-this.dew),130,3800)},
 get top(){return this.base+lerp(260,7200,Math.pow(this.inst,1.7))},
 step(dt){const a=(this.wdir*D2R-DATA.info.crs)+Math.PI,v=this.wspd*KT*1.5;this.off[0]-=Math.sin(a)*v*dt;this.off[1]+=Math.cos(a)*v*dt;this.evo+=dt*(.0016+.004*this.inst);this.flash*=Math.exp(-dt*7);
  if(this.storm&&this.rain>.2&&Math.random()<dt*.16){this.flash=1;const d=1500+Math.random()*9000;audio?.thunder?.(d)}},
 // identisch zur Shaderfunktion cuMap
 cu(x,z){const u=(x+this.off[0])/15000,v=(z+this.off[1])/15000,a=ns(u+this.evo*.05,v,0),b=ns(u*2.3+.37,v*2.3-this.evo*.11,1),m=a*.62+b*.38;return sst(1.02-this.cover*.98,1.32-this.cover*.72,m+.18*this.cover)*1},
 dens(x,y,z){const c=this.cu(x,z);if(c<=0||y<this.base)return 0;const t=this.base+(this.top-this.base)*lerp(.3,1,c),h=(y-this.base)/(t-this.base);if(h>1)return 0;return clamp(c*1.5*sst(0,.08,h)*(1-sst(.6,1,h))-.18,0,1)},
 // dieselbe Dichte wie im Wolkenshader (für Dunst am Flugzeug, Rütteln, Belichtung)
 n3(x,y,z,k){const N=64,D=DATA.noise3,f=v=>(v-Math.floor(v))*N-.5;x=f(x);y=f(y);z=f(z);const i=Math.floor(x),j=Math.floor(y),l=Math.floor(z),a=x-i,b=y-j,c=z-l,g=(p,q,r)=>D[((((r+N)%N)*N+(q+N)%N)*N+(p+N)%N)*2+k]/255,m=r=>lerp(lerp(g(i,j,r),g(i+1,j,r),a),lerp(g(i,j+1,r),g(i+1,j+1,r),a),b);return lerp(m(l),m(l+1),c)},
 cd(x,y,z){const B=this.base,T=this.top;if(y<B||y>T||this.cover<.01)return 0;const th=T-B,h0=(y-B)/th,X=x+this.off[0],Y=y-this.evo*260,Z=z+this.off[1],n=(s,k,dy=0)=>this.n3(X/s,(Y+dy)/s,Z/s,k),k1=(300+Math.min(th,3000)*.9)*sst(.02,.6,h0),k2=620*sst(0,.25,h0);
  const c=this.cu(x+(n(9000,0)-.5)*k1+(n(2700,0)-.5)*k2,z+(n(9000,1)-.5)*k1+(n(2700,1)-.5)*k2);if(c<=.01)return 0;const tp=lerp(.22,1,c),h=h0/tp;if(h>1)return 0;const I=sst(.1,.7,this.inst),pr=sst(0,.05,h)*(1-sst(lerp(.2,.55,I),1,h)),s=lerp(2300,3300,I);
  let d=Math.max(c-Math.pow(h,1.6)*.42*(1-c*.4),0)*pr*1.75+this.storm*sst(.72,.95,h)*c*.5;d-=(1-n(s,0))*lerp(.78,1.3,I*.7)*sst(-.1,.25,h);if(d<=0)return 0;const ag=n(s,1);d-=(1-n(s*.19,1,this.evo*90))*.34*(1-Math.min(d,.8));d-=(1-ag)*.16;d-=(1-n(168,1))*.2*(1-Math.min(d*.8,.75));d-=(1-n(390,0,this.evo*60))*.62+(1-n(58,1))*.26-.1;return clamp(d*1.9,0,1)},
 // Aufwind unter und in Quellwolken, Absinken dazwischen
 up(x,y,z){const c=this.cu(x,z),V=.6+this.inst*5+this.storm*9,h=y/this.top;if(h>1.1)return 0;const p=Math.sin(Math.PI*clamp(h,0,1));return (c>.02?c*V:-.28*V*this.cover)*p*sst(0,250,y)},
 apply(s){const h=s.p.y,a=(this.wdir+clamp(h/300,0,20))*D2R-DATA.info.crs,v=this.wspd*KT*(1+clamp(h/5000,0,1.6)),d=this.dens(s.p.x,h,s.p.z);s.wind.set(-Math.sin(a)*v,0,Math.cos(a)*v);
  const li=s.a.prop?.6:1,low=1-sst(1500,4000,h);s.gust=(this.gust*2.2*low*(.35+this.wspd/22)+d*(.8+this.inst*2.6+this.storm*3)+this.storm*.4)*li;s.up=this.up(s.p.x,h,s.p.z);s.dT=this.temp-15;s.cloud=d}};
{try{const q=JSON.parse(localStorage.getItem('fs-wetter')||'null');if(q)for(const k in WX0)if(typeof q[k]=='number')WX[k]=q[k]}catch{}}
const wxSave=()=>{try{localStorage.setItem('fs-wetter',JSON.stringify(Object.fromEntries(Object.keys(WX0).map(k=>[k,WX[k]]))))}catch{}};
const WXS=[['hour','Uhrzeit',0,24,.25,v=>`${Math.floor(v)%24}:${String(Math.round(v%1*60)).padStart(2,'0')} Uhr`],['cover','Bewölkung',0,1,.01,v=>Math.round(v*8)+' Achtel'],['inst','Wolkenhöhe',0,1,.01,()=>`bis ${Math.round(WX.top/FT/500)*500} ft`],['temp','Temperatur',-15,38,1,v=>v+' °C'],['dew','Taupunkt',-20,30,.5,()=>`Untergrenze ${Math.round(WX.base/FT/100)*100} ft`],['wdir','Windrichtung',0,360,5,v=>v+'°'],['wspd','Windstärke',0,45,1,v=>v+' kt'],['gust','Böen, Turbulenz',0,1,.01,v=>v<.15?'ruhig':v<.4?'leicht':v<.7?'mäßig':'stark'],['vis','Sicht',.5,80,.5,v=>String(v).replace('.',',')+' km'],['rain','Niederschlag',0,1,.01,v=>v<.05?'keiner':v<.35?'leicht':v<.7?'mäßig':'stark']];
function wxUI(){const e=$('wx');if(!e.children.length){e.innerHTML=`<div class="seg" id="wxp">${Object.entries(WXP).map(([k,p])=>`<button data-p="${k}">${p.n}</button>`).join('')}</div><div id="wxs">${WXS.map(([k,n,a,b,s])=>`<label>${n}<output id="wo-${k}"></output><input type="range" id="wi-${k}" min="${a}" max="${b}" step="${s}"></label>`).join('')}</div>`;
  e.addEventListener('input',v=>{const k=v.target.id.slice(3);WX[k]=+v.target.value;if(k=='dew'||k=='temp')WX.dew=Math.min(WX.dew,WX.temp-.8);if(k!='hour'&&k!='wdir')WX.storm=WX.inst>.85&&WX.rain>.4&&WX.cover>.45?1:0;wxUI();env()});
  $('wxp').addEventListener('click',v=>{const p=WXP[v.target.dataset.p];if(p){for(const k in p)if(k!='n')WX[k]=p[k];wxUI();env()}})}
 for(const [k,,,,,f] of WXS){$('wi-'+k).value=WX[k];$('wo-'+k).textContent=f(WX[k])}for(const b of $('wxp').children){const p=WXP[b.dataset.p];b.setAttribute('aria-pressed',Object.keys(p).every(k=>k=='n'||Math.abs(p[k]-WX[k])<1e-6))}wxSave()}
