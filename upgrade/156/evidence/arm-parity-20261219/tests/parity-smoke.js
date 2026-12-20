
document.querySelector('#identity').textContent = navigator.userAgent;
const results = [];
const assert = (ok, message) => {if (!ok) throw Error(message);};
const timeout = (promise, ms=120000) => new Promise((resolve,reject) => {
  const timer=setTimeout(()=>reject(Error('timed out')),ms);
  promise.then(x=>{clearTimeout(timer);resolve(x)},e=>{clearTimeout(timer);reject(e)});
});
async function check(name, fn) {
  try {await timeout(Promise.resolve().then(fn)); results.push({name,status:'PASS'});}
  catch(e) {results.push({name,status:'FAIL',error:String(e)});}
  const result=results.at(-1), item=document.createElement('li');
  item.className=result.status; item.textContent=name+': '+result.status+(result.error?' — '+result.error:'');
  document.querySelector('#results').append(item);
  console.log('ARMPARITY '+JSON.stringify(result));
}
async function run() {
  await check('JavaScript and international text',()=>{
    assert((2n**63n)+1n===9223372036854775809n,'BigInt arithmetic');
    assert(new Intl.NumberFormat('de-DE').format(1234.5)==='1.234,5','Intl data');
    assert('e\u0301'.normalize('NFC')==='é','Unicode normalization');
  });
  await check('WebAssembly and surviving worker',async()=>{
    const code=`onmessage=e=>{const w=new WebAssembly.Instance(new WebAssembly.Module(new Uint8Array([0,97,115,109,1,0,0,0,1,5,1,96,0,1,127,3,2,1,0,7,5,1,1,102,0,0,10,6,1,4,0,65,42,11])));postMessage(w.exports.f()+e.data)}`;
    const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
    const a=new Worker(url),b=new Worker(url);
    const ask=(worker,value)=>new Promise((resolve,reject)=>{worker.onmessage=e=>resolve(e.data);worker.onerror=reject;worker.postMessage(value);});
    try {assert(await ask(a,1)===43,'worker A');assert(await ask(b,2)===44,'worker B');a.terminate();assert(await ask(b,3)===45,'survivor');}
    finally {a.terminate();b.terminate();URL.revokeObjectURL(url);}
  });
  await check('Canvas pixels',()=>{
    const c=document.createElement('canvas'),ctx=c.getContext('2d');
    ctx.fillStyle='rgb(32,191,96)';ctx.fillRect(0,0,2,2);
    assert(Array.from(ctx.getImageData(0,0,1,1).data).join(',')==='32,191,96,255','pixel mismatch');
  });
  await check('Local storage',()=>{
    const key='arm-parity-test';localStorage.setItem(key,'156');
    assert(localStorage.getItem(key)==='156','readback');localStorage.removeItem(key);
  });
  await check('IndexedDB write and reopen',async()=>{
    let db;
    const open=()=>new Promise((resolve,reject)=>{
      const req=indexedDB.open('arm-parity-test',1);
      req.onupgradeneeded=()=>req.result.createObjectStore('checks');
      req.onerror=()=>reject(req.error);req.onsuccess=()=>resolve(req.result);
    });
    try {
      db=await open();await new Promise((resolve,reject)=>{const tx=db.transaction('checks','readwrite');tx.objectStore('checks').put(156,'version');tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);});
      db.close();db=await open();
      const value=await new Promise((resolve,reject)=>{const req=db.transaction('checks').objectStore('checks').get('version');req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);});
      assert(value===156,'reopen readback');
    } finally {if(db)db.close();}
  });
  await check('WebRTC offer and close',async()=>{
    for(let i=0;i<3;i++) {
      const pc=new RTCPeerConnection({iceServers:[]});
      try {pc.createDataChannel('parity');const offer=await pc.createOffer();assert(offer.type==='offer'&&offer.sdp.includes('m=application'),'offer');}
      finally {pc.close();}
    }
  });
  await check('Offline WebAudio rendering',async()=>{
    const audio=new OfflineAudioContext(1,4096,48000),osc=audio.createOscillator();
    osc.connect(audio.destination);osc.start();const buffer=await audio.startRendering();
    assert(buffer.getChannelData(0).some(v=>Math.abs(v)>0.01),'silent offline render');
  });
  for(const type of ['webgl','webgl2']) await check(type+' pixel rendering',()=>{
    const c=document.createElement('canvas'),gl=c.getContext(type);
    assert(gl,'context unavailable');gl.clearColor(32/255,191/255,96/255,1);gl.clear(gl.COLOR_BUFFER_BIT);
    const pixel=new Uint8Array(4);gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
    assert(pixel.join(',')==='32,191,96,255','pixel mismatch '+pixel);
    const lose=gl.getExtension('WEBGL_lose_context');if(lose)lose.loseContext();
  });
  await check('MediaSource codec availability',()=>{
    for(const codec of ['video/mp4; codecs="avc1.42E01E"','audio/mp4; codecs="mp4a.40.2"','video/webm; codecs="vp9"','audio/webm; codecs="opus"'])
      assert(MediaSource.isTypeSupported(codec),'unsupported '+codec);
  });
  await check('H264/AAC playback, seek and replay',async()=>{
    const frame=document.createElement('iframe');frame.width=680;frame.height=460;
    let listener;
    try {
      await timeout(new Promise((resolve,reject)=>{
        const ended=[];let replay=false;
        listener=e=>{
          if(e.source!==frame.contentWindow||e.data?.type!=='arm-parity-media')return;
          const message=e.data.event;
          if(message.startsWith('ENDED '))ended.push(message);
          if(message==='SEEK_REPLAY')replay=true;
          if(message==='COMPLETE'){
            try {assert(replay&&ended.length===2&&ended.every(x=>Number(x.match(/frames=(\d+)/)?.[1])>0),'playback/seek evidence '+ended);resolve();}
            catch(error){reject(error);}
          }
          if(/^(ERROR|FAIL|BUFFER_ERROR)/.test(message))reject(Error(message));
        };
        window.addEventListener('message',listener);
        frame.src='file:///SYS:ParityMediaCheck.html';document.body.append(frame);
      }),110000);
    } finally {window.removeEventListener('message',listener);frame.remove();}
  });
  console.log('ARMPARITY COMPLETE '+JSON.stringify(results));
  document.title='Feature checks complete: '+results.filter(r=>r.status==='PASS').length+'/'+results.length;
}
run().catch(e=>console.log('ARMPARITY HARNESS_ERROR '+String(e)));
