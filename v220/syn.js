'use strict';
// Errechnete Klänge: entstehen beim ersten Gebrauch im Gerät und brauchen darum keine Daten. Schleifen sind nahtlos (Rauschen im Kreis gefiltert, Töne mit ganzen Schwingungen)
const SYN=(()=>{const R=32000,P2=Math.PI*2;
 const rg=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
 const ns=(n,s)=>{const r=rg(s),o=new Float32Array(n);for(let i=0;i<n;i++)o[i]=r()*2-1;return o};
 // Filter zweiter Ordnung; loop: Einschwingen mit dem Ende der Schleife, damit Anfang und Ende zusammenpassen
 const bq=(x,ty,f,Q=.707,loop=1)=>{const w=P2*f/R,c=Math.cos(w),a=Math.sin(w)/2/Q,a0=1+a,b=ty=='l'?[(1-c)/2,1-c,(1-c)/2]:ty=='h'?[(1+c)/2,-1-c,(1+c)/2]:[a,0,-a],b0=b[0]/a0,b1=b[1]/a0,b2=b[2]/a0,a1=-2*c/a0,a2=(1-a)/a0,n=x.length,o=new Float32Array(n);let x1=0,x2=0,y1=0,y2=0;
  for(let i=loop?-Math.min(n,R):0;i<n;i++){const v=x[i<0?i+n:i],y=b0*v+b1*x1+b2*x2-a1*y1-a2*y2;x2=x1;x1=v;y2=y1;y1=y;if(i>=0)o[i]=y}return o};
 const nrm=(x,v=.122)=>{let s=0;for(const q of x)s+=q*q;s=v/Math.sqrt(s/x.length+1e-12);for(let i=0;i<x.length;i++)x[i]*=s;return x},pk=(x,v=.85)=>{let m=1e-9;for(const q of x)m=Math.max(m,Math.abs(q));for(let i=0;i<x.length;i++)x[i]*=v/m;return x};
 const mix=(...l)=>{const o=new Float32Array(l[0][0].length);for(const[x,g]of l)for(let i=0;i<o.length;i++)o[i]+=x[i]*g;return o},sat=(x,k)=>{nrm(x,1);for(let i=0;i<x.length;i++)x[i]=Math.tanh(x[i]*k);return x},am=(x,f)=>{for(let i=0;i<x.length;i++)x[i]*=f(i/R,i/x.length);return x};
 const band=(n,s,lo,hi,Q=.8)=>nrm(bq(bq(ns(n,s),'h',lo,Q),'l',hi,Q),1);
 // Kennklang im Leerlauf je Triebwerk. f: [Hz bei Leerlaufdrehzahl, Stärke]: Kernwelle mit halber und mehrfacher Ordnung, Fanschaufeln mit Seitenbändern der Welle; n: Rauschbänder [Hz, Güte, Stärke]; d: Verstimmung der Triebwerke (Schwebung)
 const SIG={a320:{f:[[140,.85],[70,.5],[210,.3],[280,.36],[420,.12],[600,.17],[583,.07],[617,.07],[1200,.04]],n:[[88,.9,.75],[330,1.1,.3]],d:.006,a:.18},
  b738:{f:[[145,.55],[290,.55],[72.5,.35],[435,.3],[425,.24],[407,.1],[443,.1],[580,.12],[870,.07]],n:[[105,.9,.7],[520,1,.34]],d:.0045,a:.12},
  a20n:{f:[[183,.9],[91.5,.62],[366,.3],[274,.28],[220,.36],[208,.13],[232,.13],[440,.1]],n:[[70,.8,.85],[200,1.4,.3]],d:.0085,a:.34},
  b38m:{f:[[205,.8],[102.5,.55],[410,.42],[307,.2],[289,.32],[273,.11],[305,.11],[615,.16]],n:[[82,.8,.75],[260,1.3,.3]],d:.0065,a:.28},
  b789:{f:[[121,.7],[60.5,.5],[242,.5],[363,.2],[157,.42],[148,.15],[166,.15],[471,.1],[726,.14]],n:[[58,.7,.95],[210,1,.3]],d:.005,a:.2},
  b744:{f:[[101,.7],[50.5,.5],[202,.5],[303,.34],[404,.16],[498,.18],[485,.08],[511,.08]],n:[[62,.7,1.05],[190,.9,.45]],d:.011,a:.26},
  a388:{f:[[126,.55],[63,.6],[252,.42],[189,.22],[105,.42],[210,.2],[232,.3],[222,.12],[242,.12]],n:[[50,.7,1.05],[135,.9,.45]],d:.008,a:.24}};
 SIG.a21n={...SIG.a20n,f:SIG.a20n.f.map(([f,a],i)=>[f*(i<4?1.03:1.05),a*(i>3?1.25:1)]),d:.0095};
 const sig=k=>{const q=SIG[k],L=6,n=L*R,o=new Float32Array(n),r=rg(k.charCodeAt(1)*77+k.charCodeAt(2)),cy=f=>Math.round(f*L);for(const[f,a]of q.f)for(const[d,g]of[[1,1],[1+q.d,.72]]){const w=P2*cy(f*d)/n,p=r()*6,m=P2*(2+(r()*5|0))/n,e=r()*6;let c=Math.cos(w),s=Math.sin(w),x=Math.cos(p),y=Math.sin(p);for(let i=0;i<n;i++){o[i]+=y*a*g*(1+q.a*Math.sin(m*i+e));const t=x*c-y*s;y=x*s+y*c;x=t}}
  const l=[[nrm(o,1),1]];q.n.forEach(([f,Q,a],i)=>l.push([am(nrm(bq(bq(ns(n,31+i),'b',f,Q),'b',f,Q*.7),1),(t,u)=>1+.3*Math.sin(P2*(3+i*2)*u+i)),a]));return nrm(bq(sat(mix(...l),.85),'h',38))};
 // Ausschwingende Eigenformen: [Hz, Stärke, Abklingzeit s]
 const hit=(T,modes,s,bur)=>{const n=T*R|0,o=new Float32Array(n),r=rg(s);for(const[f,a,d]of modes){const w=P2*f*(.94+r()*.12)/R,p=r()*.6;for(let i=0;i<n;i++)o[i]+=Math.sin(w*i+p)*a*Math.exp(-i/R/d)}if(bur){const b=bq(bq(ns(n,s+9),'l',bur[0],.7,0),'h',30,.7,0);nrm(b,1);for(let i=0;i<n;i++)o[i]+=b[i]*bur[1]*Math.exp(-i/R/bur[2])}for(let i=0;i<n;i++)o[i]*=Math.min(1,i/48)*Math.min(1,(n-i)/400);return pk(o)};
 // Hydraulik-Kraftübertragung (PTU) des A320: Motor-Pumpen-Satz reißt an, sägt kurz und bleibt stehen; Grundton folgt der Drehzahl (neun Kolben), das Knurren kommt von der Welle
 const bark=s=>{const r=rg(s*91+5),T=.40+r()*.05,n=T*R|0,o=new Float32Array(n),top=455+r()*45,N=bq(ns(n,s+70),'b',1150,.9,0);nrm(N,1);let p=0,q=0;for(let i=0;i<n;i++){const t=i/R,u=t/T,f=top*(.30+.70*Math.pow(Math.min(1,t/.085),.6))*(1-.10*Math.max(0,u-.2))*(1-.62*Math.max(0,(u-.72)/.28)**1.5);p+=f/R;q+=f/9/R;const e=Math.min(1,t/.018)*(u>.78?Math.max(0,(1-u)/.22)**1.3:1),g=.62+.38*Math.sin(P2*q*2);let v=0;for(let h=1;h<=11;h++){const F=f*h,fm=1/(1+((F-620)/420)**2)+.75/(1+((F-1500)/520)**2)+.22;v+=Math.sin(P2*p*h+h*h*.7)*fm/Math.pow(h,.55)}o[i]=Math.tanh((v*g*.8+N[i]*.42*g+Math.sin(P2*p/2)*.5)*.9)*e}return pk(bq(o,'l',3600,.7,0),.8)};
 const rat=s=>{const r=rg(s*13+3),n=.8*R|0,o=new Float32Array(n);for(let k=0;k<26;k++){const t0=Math.pow(r(),1.7)*.6,f=650+r()*2300,d=.006+r()*.02,a=(.3+r())*Math.exp(-t0*4.2),i0=t0*R|0;for(let i=i0;i<n&&i<i0+R*.12;i++){const t=(i-i0)/R;o[i]+=Math.sin(P2*f*t)*a*Math.exp(-t/d)}}const b=bq(bq(ns(n,s),'h',300,.7,0),'l',1500,.7,0);nrm(b,.25);for(let i=0;i<n;i++)o[i]+=b[i]*Math.exp(-i/R/.16);return pk(o,.8)};
 const chirp=s=>{const r=rg(s*17+2),T=.11+r()*.11,n=T*R|0,o=new Float32Array(n),f0=900+r()*500,N=bq(ns(n,s+40),'b',f0*1.4,.8,0);nrm(N,1);let p=0;for(let i=0;i<n;i++){const u=i/n;p+=f0*(1-.28*u+.02*Math.sin(i*.021))/R;o[i]=(Math.sin(P2*p)*.42+Math.sin(P2*p*2.02)*.16+N[i]*.75)*Math.min(1,u*9)*(1-u)**1.4}return pk(o,.8)};
 const M={...Object.fromEntries(Object.keys(SIG).map(k=>['sig_'+k,[6,()=>sig(k)]])),
  // Brennkammer- und Strahlgrollen; die Sättigung legt Obertöne bei 100 bis 300 Hz an, damit es auch kleine Lautsprecher tragen
  n_bass:[7,n=>{const a=am(band(n,1,34,78),(t,u)=>1+.25*Math.sin(P2*9*u)+.16*Math.sin(P2*23*u+1));return nrm(bq(bq(mix([sat(a,1.5),1],[band(n,2,80,165),.55],[band(n,3,160,290),.2]),'h',36),'l',340))}],
  n_roll:[6,n=>nrm(mix([band(n,4,42,120),1],[band(n,5,120,330),.62],[band(n,6,420,1500),.17],[band(n,8,1500,3800),.05]))],
  n_pack:[6,n=>nrm(mix([band(n,11,120,420),.8],[band(n,12,420,1900),.55],[band(n,13,1900,5200),.16],[nrm(bq(ns(n,14),'b',435,9),1),.22],[nrm(bq(ns(n,15),'b',880,12),1),.1]))],
  n_buf:[7,n=>{const r=band(n,21,1.5,9),a=band(n,22,24,72);return nrm(am(mix([sat(a,1.6),1],[band(n,23,80,190),.5],[band(n,24,200,520),.16]),t=>clamp(1+.5*r[Math.min(n-1,t*R|0)],.15,2.4)))}],
  n_brk:[5,n=>nrm(am(mix([band(n,25,90,170),1],[band(n,26,260,620),.5],[nrm(bq(ns(n,27),'b',118,11),1),.7]),(t,u)=>1+.35*Math.sin(P2*35*u)))],
  n_hyd:[4,n=>{const o=new Float32Array(n);for(const[f,a]of[[98,.5],[196,.35],[392,.8],[402,.25],[784,.3],[1176,.16],[1568,.06]])for(let i=0;i<n;i++)o[i]+=Math.sin(P2*Math.round(f*4)*i/n+f)*a;return nrm(mix([nrm(o,1),1],[band(n,28,150,900),.35]))}],
  w_mot:[2,n=>{const o=new Float32Array(n);for(const[f,a]of[[48,.5],[96,.7],[192,.5],[288,.34],[576,.22],[610,.12],[1150,.07]])for(let i=0;i<n;i++)o[i]+=Math.sin(P2*f*2*i/n+f)*a;return nrm(mix([sat(o,.9),1],[nrm(band(n,31,120,800),1),.3]))}],
  w_wet:[0,()=>{const n=.5*R|0,a=band(n,33,380,2400);for(let i=0;i<n;i++){const u=i/n;a[i]*=Math.sin(Math.PI*u)**.8*(.6+.4*u)}return pk(a,.6)}],
  // trockene Scheibe: Gummi haftet und rutscht im Wechsel
  w_dry:[0,()=>{const n=.5*R|0,o=new Float32Array(n),N=band(n,35,500,2600),r=rg(8);let p=0,q=0,f=31;for(let i=0;i<n;i++){const u=i/n;if(!(i%900))f=26+r()*16;q+=f/R;const s=q%1;p+=(290+150*s+60*Math.sin(u*9))/R;o[i]=(Math.sin(P2*p)*.5+Math.sin(P2*p*2)*.33+Math.sin(P2*p*3)*.2+N[i]*.45)*Math.exp(-s*2.6)*Math.sin(Math.PI*u)**.5}return pk(bq(o,'l',2600,.7,0),.7)}]};
 for(let i=0;i<4;i++)M['ptu'+i]=[0,()=>bark(i+1)];
 for(let i=0;i<3;i++){M['td'+i]=[0,()=>hit(.75,[[33,.7,.2],[49,1,.17],[71,1,.13],[108,.9,.1],[164,.75,.08],[246,.45,.05]],50+i*7,[420,.35,.07])];M['rat'+i]=[0,()=>rat(i+1)];M['chp'+i]=[0,()=>chirp(i+1)];
  M['jt'+i]=[0,()=>hit(.2,[[56,.8,.045],[92,1,.036],[148,.85,.03],[236,.5,.022]],90+i*5,[650,.2,.012])]}
 M.clt=[0,()=>hit(.1,[[120,.6,.02],[205,1,.015],[390,.4,.009]],120,[1100,.2,.006])];M.lock=[0,()=>hit(.45,[[62,.8,.11],[96,1,.08],[188,.5,.05],[415,.22,.035],[760,.12,.02]],130,[900,.25,.03])];M.w_clk=[0,()=>hit(.12,[[88,1,.02],[176,.6,.016],[430,.3,.01]],140,[1500,.25,.006])];
 return{has:n=>n in M,len:n=>M[n][0],R,raw:n=>M[n][1](M[n][0]*R),buf(c,n){const x=this.raw(n),L=M[n][0],p=L?R*.3|0:0,b=c.createBuffer(1,x.length+p,R),d=b.getChannelData(0);d.set(x);if(p)d.set(x.subarray(0,p),x.length);return b}}})();
