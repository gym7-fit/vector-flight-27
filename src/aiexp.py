# Eigene Flugzeugmodelle mit ausgefahrenem Fahrwerk aus dem Simulator ausgeben (Grundlage der vereinfachten Verkehrsmodelle)
import sys,base64,json;sys.path.insert(0,'/home/claude/lib')
import http.server,threading,functools
from playwright.sync_api import sync_playwright
import mock
from de1 import Q
K=sys.argv[1:] or ['a320','a20n','a21n','b738','b38m','b744','b789','a388','c172']
sv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory='/home/claude/sim'));threading.Thread(target=sv.serve_forever,daemon=True).start()
JS="""async k=>{cfg.k=k;setup('bahn');await new Promise(r=>{const t=setInterval(()=>{if(model!==ph){clearInterval(t);r()}},100)});await new Promise(r=>setTimeout(r,2500));start();await new Promise(r=>setTimeout(r,1500));sim.fl=sim.flp=0;sim.gp=1;animate(model,sim,.01,1,0);model.updateMatrixWorld(true);const I=model.matrixWorld.clone().invert(),P=[],N=[];model.traverse(o=>{if(!o.isMesh||!o.visible||o.isSprite||o.material.transparent&&o.material.opacity<.5)return;for(let q=o.parent;q;q=q.parent)if(!q.visible)return;const g=o.geometry,p=g.attributes.position,x=g.index,M=I.clone().multiply(o.matrixWorld),v=new THREE.Vector3,n=x?x.count:p.count,s=P.length/3;for(let i=0;i<n;i++){v.fromBufferAttribute(p,x?x.getX(i):i).applyMatrix4(M);P.push(v.x,v.y,v.z)}N.push([o.name||'',s,n,o.material.name||'',o.material.map?1:0])});const b=new Uint8Array(new Float32Array(P).buffer);let s='';for(let i=0;i<b.length;i+=32768)s+=String.fromCharCode(...b.subarray(i,i+32768));return [btoa(s),N,sim.a.H]}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']);pg=b.new_page(viewport={'width':300,'height':160})
    pg.route('**/*',lambda r: r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith('blob') else mock.handle(r,True,()));pg.add_init_script("localStorage.setItem('flugsim3',JSON.stringify({apt:'KSFO',q:.4}))")
    pg.goto(f'http://127.0.0.1:{sv.server_port}/index.html');pg.wait_for_function("document.getElementById('go')&&!document.getElementById('go').disabled",timeout=200000)
    for k in K:
        d,n,H=pg.evaluate(JS,k);raw=base64.b64decode(d);open(f'/home/claude/raw/ai/{k}.f32','wb').write(raw);json.dump({'n':n,'H':H},open(f'/home/claude/raw/ai/{k}.json','w'));print(k,len(raw)//36,'Dreiecke',len(n),'Teile')
    b.close()
