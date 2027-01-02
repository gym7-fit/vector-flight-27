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
 return{get ok(){return ok},H,PV,get mat(){return mat},mesh,on:f=>ok?f():cb.push(f),
  belt:s=>Math.asin(Math.min(.5,Math.max(-.02,(s-.67)/7.2)))-.046,arm:l=>Math.asin(Math.min(.9,Math.max(0,l/7.33))),lift:s=>Math.max(0,Math.max(s,2.95)-1.45)}})();
