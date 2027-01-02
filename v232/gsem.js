"use strict";
// Vorfeldgeräte nach echten Vorbildern (Modelle aus FlightGear, GPL): Paket laden, Netze an KI-Abfertigung und eigene Abfertigung geben. Nase zeigt nach -z, Maße in Metern
const GSEM=(()=>{const H={},cb=[];let ok=0,mat=null;
 // Drehpunkte: Förderband hinten, Scherenarme in der Mitte
 const PV={bb:[0,.62,2.6],c1:[0,1.27,1.185],c2:[0,1.27,1.185]};
 async function load(){if(!SIZE.gse)return;try{const K=await getPack('gse'),t=await K.tex('gse.webp');t.flipY=false;t.anisotropy=8;t.needsUpdate=true;mat=bmat({vertexColors:true,map:t,side:2});
  for(const k in K.h.m){const m=K.h.m[k],A=K.buf.slice(K.base+m.o,K.base+m.o+m.v*28).buffer,F=new THREE.InterleavedBuffer(new Float32Array(A),7),N=new THREE.InterleavedBuffer(new Int8Array(A),28),C=new THREE.InterleavedBuffer(new Uint8Array(A),28),g=new THREE.BufferGeometry;const pv=PV[k];if(pv){const f=F.array;for(let i=0;i<f.length;i+=7)for(let j=0;j<3;j++)f[i+j]-=pv[j]}
   g.setAttribute('position',new THREE.InterleavedBufferAttribute(F,3,0));g.setAttribute('uv',new THREE.InterleavedBufferAttribute(F,2,5));g.setAttribute('normal',new THREE.InterleavedBufferAttribute(N,3,12,true));g.setAttribute('color',new THREE.InterleavedBufferAttribute(C,3,16,true));g.setIndex(new THREE.BufferAttribute(new Uint16Array(K.buf.slice(K.base+m.io,K.base+m.io+m.i*2).buffer),1));g.computeBoundingSphere();g.computeBoundingBox();g.dispose=()=>{};H[k]=g}
  ok=1;cb.forEach(f=>f())}catch(e){bLog('Vorfeldgeräte: '+e.message)}}
 setTimeout(load,1500);
 const mesh=(k,x=0,y=0,z=0)=>{const o=new THREE.Mesh(H[k],mat);o.position.set(x,y,z);o.castShadow=o.receiveShadow=true;return o};
 // Hub und Neigung: Bandspitze auf Schwellenhöhe, Scherenwinkel je Hub, Kastenhub je Türhöhe
 // Grundriss eines Geräts als gedrehtes Rechteck [x,z,halbe Breite,halbe Länge,sin,cos]; Überschneidung nach dem Trennachsensatz
 const BX={bt:[-.8,.8,-1.65,1.9],ct:[-.85,.85,-2,1.8],dl:[-1.25,1.25,-2.9,2.5],bl:[-1.25,1.05,-4.5,2.7],hl:[-1.8,1.8,-4.4,4.4],cc:[-1.65,1.65,-4.96,4.96],fu:[-1.65,1.65,-5.15,5.15],gp:[-.9,.9,-3.3,1.9],ast:[-1.3,1.3,-3.4,3.4],tug:[-1.3,1.3,-4.1,4.1],sw:[-1.2,1.2,-3.4,4.2],cob:[-1.35,1.35,-5,5],fm:[-1,1,-2.6,2.6],ice:[-1.4,1.4,-5,5]},
  ob=(b,x,z,a,g=0)=>{const c=Math.cos(a),s=Math.sin(a),u=(b[0]+b[1])/2,v=(b[2]+b[3])/2;return[x+u*c+v*s,z-u*s+v*c,(b[1]-b[0])/2+g,(b[3]-b[2])/2+g,s,c]},
  hit=(A,B)=>{const dx=B[0]-A[0],dz=B[1]-A[1];if(Math.hypot(dx,dz)>A[2]+A[3]+B[2]+B[3])return false;for(const[s,c]of[[A[4],A[5]],[B[4],B[5]]])for(const[ux,uz]of[[c,-s],[s,c]]){const r=o=>o[2]*Math.abs(o[5]*ux-o[4]*uz)+o[3]*Math.abs(o[4]*ux+o[5]*uz);if(Math.abs(dx*ux+dz*uz)>r(A)+r(B))return false}return true};
 return{get ok(){return ok},H,PV,BX,ob,hit,get mat(){return mat},mesh,on:f=>ok?f():cb.push(f),
  belt:s=>Math.asin(Math.min(.5,Math.max(-.02,(s-.67)/7.2)))-.046,arm:l=>Math.asin(Math.min(.9,Math.max(0,l/7.33))),lift:s=>Math.max(0,Math.max(s,2.95)-1.45)}})();
