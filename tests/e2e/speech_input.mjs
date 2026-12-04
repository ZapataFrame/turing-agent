import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {createInterface} from 'node:readline';
import {mkdir} from 'node:fs/promises';
import {chromium} from 'playwright-core';
const python=process.env.KIOSK_PYTHON||(process.platform==='win32'?'.venv/Scripts/python.exe':'.venv/bin/python');
const server=spawn(python,['-m','tests.e2e.fixture_server'],{env:{...process.env,KIOSK_FAKE_STT:'1'},stdio:['ignore','pipe','inherit']});
const stdout=createInterface({input:server.stdout});let browser;
try {
 const origin=await Promise.race([
  once(stdout,'line').then(([line])=>line),
  once(server,'exit').then(([code])=>{throw new Error('Fixture server exited: '+code);}),
 ]);
 browser=await chromium.launch({executablePath:process.env.KIOSK_CHROMIUM,args:['--enable-unsafe-swiftshader','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']});
 const context=await browser.newContext({viewport:{width:1366,height:768},permissions:['microphone']});
 await context.addInitScript(()=>{
  const getMedia=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
  window.streams=[];
  navigator.mediaDevices.getUserMedia=async constraints=>{
   if(window.denyCapture)throw new DOMException('denied','NotAllowedError');
   const stream=await getMedia(constraints);window.streams.push(stream);return stream;
  };
 });
 const page=await context.newPage();const errors=[];let queries=0;
 page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(r.url().endsWith('/api/query'))queries++;});
 await page.goto(origin);
 const mic=page.locator('#microphone');
 await mic.waitFor();await page.waitForFunction(()=>!document.querySelector('#microphone').disabled);
 // Release during a delayed session response: no orphaned capture may lock the editor.
 let releaseSession,sessionArrived;
 const sessionStarted=new Promise(resolve=>sessionArrived=resolve);
 await page.route('**/api/sessions',async route=>{
  const response=await route.fetch();sessionArrived();await new Promise(resolve=>releaseSession=resolve);await route.fulfill({response});
 });
 await mic.click();await sessionStarted;await mic.click();releaseSession();
 await page.waitForFunction(()=>!document.querySelector('#session-tools').hidden&&!document.querySelector('#question').readOnly);
 await page.unroute('**/api/sessions');
 await page.locator('#question').fill('Quiero información sobre');
 await mic.click();
 await page.locator('#capture-status').getByText('Escuchando… Pulsa de nuevo para transcribir.',{exact:true}).waitFor({state:'attached'});
 await mkdir('runtime/speech-input',{recursive:true});
 await page.screenshot({path:'runtime/speech-input/recording.png'});
 await page.waitForTimeout(750);await mic.click();
 await page.waitForFunction(()=>document.querySelector('#question').value==='Quiero información sobre Ingeniería Mecatrónica');
 assert.equal(queries,0,'Dictation only fills the draft');
 assert.equal(await page.evaluate(()=>window.streams.every(s=>s.getTracks().every(t=>t.readyState==='ended'))),true);
 await page.locator('#capture-status').getByText(/Revisa el texto/).waitFor({state:'attached'});
 await page.screenshot({path:'runtime/speech-input/review.png'});
 // Denied permission preserves the draft and leaves manual input usable.
 await page.evaluate(()=>window.denyCapture=true);
 await mic.click();
 await page.locator('#capture-status').getByText(/denegado/).waitFor();
 assert.equal(await page.locator('#question').inputValue(),'Quiero información sobre Ingeniería Mecatrónica');
 assert.equal(await page.locator('#question').getAttribute('readonly'),null);
 await page.locator('#send').click();await page.locator('#answer-text').waitFor();
 assert.equal(queries,1,'Only explicit send submits a query');
 assert.deepEqual(errors,[]);
 console.log('Microphone flow OK: synthetic device, reviewable draft, tracks stopped, denial recovery and explicit send.');
} finally {await browser?.close();server.kill();stdout.close();}
