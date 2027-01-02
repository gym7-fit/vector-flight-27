'use strict';
// Belag unter dem Rad aus denselben Flächen, die auch gezeichnet werden: Beton mit Plattenraster oder Asphalt, dazu Mittellinienfeuer. Bewegung (bumpH) und Ton lesen beide hier.
const SURF=(()=>{const C=24,key=(i,j)=>(i+40000)*80000+j+40000;
 function grid(S){const G=S.g=new Map,{P,pi}=S;for(let t=0;t<pi.length;t+=3){const a=pi[t]*3,b=pi[t+1]*3,c=pi[t+2]*3;if(S.K[pi[t]]%4>=2.5)continue;const x0=Math.floor(Math.min(P[a],P[b],P[c])/C),x1=Math.floor(Math.max(P[a],P[b],P[c])/C),z0=Math.floor(Math.min(P[a+2],P[b+2],P[c+2])/C),z1=Math.floor(Math.max(P[a+2],P[b+2],P[c+2])/C);for(let i=x0;i<=x1;i++)for(let j=z0;j<=z1;j++){const k=key(i,j);let l=G.get(k);if(!l)G.set(k,l=[]);l.push(t)}}}
 // oberste Fläche an der Stelle (die zuletzt gezeichnete gewinnt)
 function pad(S,x,z){if(!S.g)grid(S);const l=S.g.get(key(Math.floor(x/C),Math.floor(z/C)));if(!l)return-1;const P=S.P;for(let n=l.length-1;n>=0;n--){const t=l[n],a=S.pi[t]*3,b=S.pi[t+1]*3,c=S.pi[t+2]*3,d=(ax,az,bx,bz)=>(bx-ax)*(z-az)-(bz-az)*(x-ax),u=d(P[a],P[a+2],P[b],P[b+2]),v=d(P[b],P[b+2],P[c],P[c+2]),w=d(P[c],P[c+2],P[a],P[a+2]);if(u>=0&&v>=0&&w>=0||u<=0&&v<=0&&w<=0)return S.K[S.pi[t]]}return-1}
 const near=(x,z)=>{if(typeof GDM=='undefined')return null;for(const q of GDM.values()){if(!q.sg)continue;const B=q.sg.b??=(()=>{const P=q.sg.P,b=[9e9,9e9,-9e9,-9e9];for(let i=0;i<P.length;i+=3){b[0]=Math.min(b[0],P[i]);b[1]=Math.min(b[1],P[i+2]);b[2]=Math.max(b[2],P[i]);b[3]=Math.max(b[3],P[i+2])}return b})();if(x>B[0]-50&&x<B[2]+50&&z>B[1]-50&&z<B[3]+50)return q.sg}return null};
 const rwAt=(x,z)=>{const l=DE?apC_?.r:SFD[5];for(let i=0;i<(l?.length||0);i++){const d=DE?l[i].d:INF.runways[i];if(!d)continue;const c=Math.cos(d[2]),s=Math.sin(d[2]),X=x-d[0],Z=z-d[1];if(Math.abs(X*c+Z*s)<d[4]+1&&Math.abs(-X*s+Z*c)<d[3]+1)return[d,DE?l[i].con:0]}return null};
 // o: pv befestigt, c Beton, rw Piste, k Rauheit (1 = Rollweg), a/x/z Lage des Plattenrasters, L Querfugen, W Längsfugen (m)
 function at(x,z,o={}){o.c=o.rw=o.x=o.z=o.a=0;o.L=o.W=7.5;const r=rwAt(x,z);if(r){const d=r[0];o.pv=o.rw=1;o.c=r[1]?1:0;o.k=o.c?.85:.75;o.x=d[0];o.z=d[1];o.a=d[2];o.h=d[4];o.L=15;o.W=7.6;return o}
  const S=near(x,z),q=S?pad(S,x,z):-1;if(q>=0){o.pv=1;o.c=q%4>1.5?1:0;o.k=o.c?1.15:1;o.a=DE?Math.floor((q+.5)/4)*D2R-INF.crs:0;return o}
  if(o.st){o.pv=0;return o}/* nur vermessene Flächen: beim Aufbau der Kacheln */o.pv=onPaved(x,z)?1:0;o.k=o.pv?1:6.5;return o}
 // Plattenkoordinaten: [quer zur Bahn, längs], Fugen bei ganzzahligen Vielfachen von W und L
 const uv=(o,x,z)=>{const c=Math.cos(o.a),s=Math.sin(o.a),X=x-o.x,Z=z-o.z;return[(X*c+Z*s)/o.W,(-X*s+Z*c)/o.L]};
 // Unterflurfeuer der Mittellinie zwischen zwei Radpositionen (Breite der Zwillingsbereifung)
 function lights(S,o,x0,z0,x1,z1){if(o.rw&&o.h>20){const a=uv({...o,L:30,W:1},x0,z0),b=uv({...o,L:30,W:1},x1,z1);return Math.abs(b[0])<.36&&Math.floor(a[1]+.33)!=Math.floor(b[1]+.33)?1:0}
  if(!S?.lt||o.rw)return 0;if(!S.lg){S.lg=new Map;for(let i=0;i<S.lt.length;i+=2){const k=key(Math.floor(S.lt[i]/8),Math.floor(S.lt[i+1]/8));let l=S.lg.get(k);if(!l)S.lg.set(k,l=[]);l.push(S.lt[i],S.lt[i+1])}}
  const dx=x1-x0,dz=z1-z0,q=dx*dx+dz*dz;if(q<1e-6)return 0;const I=Math.floor(x1/8),J=Math.floor(z1/8);for(let i=I-1;i<=I+1;i++)for(let j=J-1;j<=J+1;j++){const l=S.lg.get(key(i,j));if(l)for(let n=0;n<l.length;n+=2){const t=((l[n]-x0)*dx+(l[n+1]-z0)*dz)/q;if(t>0&&t<=1&&Math.hypot(x0+dx*t-l[n],z0+dz*t-l[n+1])<.36)return 1}}return 0}
 return{at,uv,lights,near}})();
