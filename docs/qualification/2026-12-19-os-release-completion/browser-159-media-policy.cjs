const fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('C:/Users/Zack/.codex/qualification/plainnvr-ptz-browser/node_modules/playwright-core');
const output='D:/PlainNVR-024-release-completion-2026-12-19/browser-media-policy.json';
(async()=>{
 const browser=await chromium.connectOverCDP('http://127.0.0.1:49229');
 const results={browser:browser.version(),partial:true,checks:[]};
 const save=()=>fs.writeFileSync(output,JSON.stringify(results,null,2)+'\n');
 const pass=(name,detail={})=>{results.checks.push({name,pass:true,...detail});save();console.log('PASS '+name)};
 let stage='connect';
 try{
  const context=browser.contexts()[0],page=context.pages()[0];
  stage='MSE';await page.goto('http://127.0.0.1:8787/');assert(!page.url().includes('login'));
  await page.locator('[data-page-target=live]').first().click();
  await page.locator('button[data-focus]').first().click();await page.locator('#startLive').click();
  await page.waitForFunction(()=>{const p=document.querySelector('#go2rtcLive');return p?.ready&&p.video.videoWidth>0&&p.currentMode==='mse'},null,{timeout:45000});
  let before=await page.evaluate(()=>document.querySelector('#go2rtcLive').video.currentTime);
  await page.waitForFunction(t=>document.querySelector('#go2rtcLive').video.currentTime>t+1,before,{timeout:15000});
  pass('MSE live decoding and clock progression');
  stage='CSP';const csp=await page.evaluate(async()=>{const r=await fetch('/');window.__inlineProbe=false;const s=document.createElement('script');s.textContent='window.__inlineProbe=true';document.body.appendChild(s);return {header:r.headers.get('Content-Security-Policy'),executed:window.__inlineProbe}});
  assert(csp.header.includes("default-src 'none'"));assert.equal(csp.executed,false);pass('CSP blocks injected inline script');
  stage='WebRTC';await page.evaluate(()=>{const p=document.querySelector('#go2rtcLive'),s=p.dataset.stream;p.stop();p.mode='webrtc';p.start(s)});
  await page.waitForFunction(()=>document.querySelector('#go2rtcLive').pc?.connectionState==='connected',null,{timeout:45000});
  const videoStats=()=>page.evaluate(async()=>{const p=document.querySelector('#go2rtcLive');const stats=await p.pc.getStats();return [...stats.values()].filter(s=>s.type==='inbound-rtp'&&s.kind==='video').map(s=>({bytesReceived:s.bytesReceived,packetsReceived:s.packetsReceived,framesDecoded:s.framesDecoded}))});
  const first=await videoStats();let last=first;
  for(let i=0;i<30;i++){await new Promise(r=>setTimeout(r,500));last=await videoStats();if(last.some((v,j)=>v.framesDecoded>Math.max(0,first[j]?.framesDecoded||0)))break}
  assert(last.some((v,j)=>v.bytesReceived>0&&v.framesDecoded>Math.max(0,first[j]?.framesDecoded||0)),'No WebRTC decoded-frame progression');pass('WebRTC decoded-frame progression',{initial:first,final:last});
  await page.evaluate(()=>{const p=document.querySelector('#go2rtcLive'),s=p.dataset.stream;p.stop();p.mode='mse,hls';p.start(s)});
  stage='recording playback';const playback=await page.evaluate(async()=>{
   const state=await(await fetch('/api/status')).json(),camera=state.cameras.find(x=>x.name==='Disposable qualification fixture');
   const list=await(await fetch('/api/segments?camera_id='+encodeURIComponent(camera.id))).json();const segment=list.segments.find(s=>s.size>0);if(!segment)throw Error('No fixture recording');
   const video=document.createElement('video');video.muted=true;video.controls=true;video.preload='auto';video.width=320;document.body.appendChild(video);
   const wait=(event,action,already)=>new Promise((resolve,reject)=>{const timer=setTimeout(()=>done(Error('Timed out '+event+' ready='+video.readyState+' network='+video.networkState+' code='+video.error?.code)),15000);function done(error){clearTimeout(timer);video.removeEventListener(event,ok);video.removeEventListener('error',bad);error?reject(error):resolve()}function ok(){done()}function bad(){done(Error('Media error '+video.error?.code+' '+video.error?.message))}video.addEventListener(event,ok,{once:true});video.addEventListener('error',bad,{once:true});try{action?.();if(already?.())done()}catch(e){done(e)}});
   try{
    await wait('loadedmetadata',()=>{video.src=segment.url;video.load()},()=>video.readyState>=1);
    await Promise.race([video.play(),new Promise((_,reject)=>setTimeout(()=>reject(Error('play timeout')),15000))]);
    await wait('playing',null,()=>!video.paused&&video.readyState>=3);
    const target=Math.min(2,video.duration/2);await wait('seeked',()=>{video.currentTime=target},()=>!video.seeking&&Math.abs(video.currentTime-target)<0.05);
    return {width:video.videoWidth,duration:video.duration,seek:video.currentTime};
   }finally{video.pause();video.remove()}
  });assert(playback.width>0&&playback.duration>0&&playback.seek>0);pass('Authenticated recording playback and seeking',playback);
  stage='navigation';const probe=await context.newPage();try{for(const url of ['https://example.invalid/','file:///etc/passwd']){let error='';try{await probe.goto(url,{timeout:10000})}catch(e){error=e.message}assert(error.includes('ERR_BLOCKED_BY_ADMINISTRATOR'),error||'Unexpected navigation allowed');pass('Managed navigation denied '+url)}}finally{await probe.close()}
  await page.bringToFront();results.partial=false;save();console.log('COMPLETE');
 }catch(e){results.failure={stage,message:e.message};save();throw e}finally{await browser.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1});
