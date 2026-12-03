import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createInterface } from 'node:readline';
import { mkdir } from 'node:fs/promises';
import { chromium } from 'playwright-core';
const output = 'runtime/ui-quick-wins';
await mkdir(output, {recursive:true});
const server = spawn('.venv/bin/python',['-m','tests.e2e.fixture_server'],{
  env:{...process.env,PYTHONDONTWRITEBYTECODE:'1',KIOSK_UI_FIXTURES:'1'},stdio:['ignore','pipe','inherit']});
const origin = (await once(createInterface({input:server.stdout}),'line'))[0];
let browser, page;
try {
  browser = await chromium.launch({executablePath:process.env.KIOSK_CHROMIUM,args:['--enable-unsafe-swiftshader']});
  const context = await browser.newContext({viewport:{width:1366,height:768},permissions:['clipboard-read','clipboard-write']});
  page = await context.newPage();
  page.setDefaultTimeout(30000);
  const errors=[]; const requests=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{ if(r.url().includes('/api/'))requests.push({path:new URL(r.url()).pathname,data:r.postDataJSON()}); });
  await page.goto(origin);
  await page.waitForFunction(()=>document.querySelector('#personalize').hidden===false);
  const question = page.getByRole('textbox',{name:'Tu pregunta'});
  const ready = ()=>page.waitForFunction(()=>document.querySelector('#send').dataset.action==='query' && !document.querySelector('#question').readOnly);
  const shot = name=>{console.log('capture',name);return page.screenshot({path:`${output}/${name}.png`});};
  const ask = async text=>{await question.fill(text);await question.press('Enter');await ready();};
  await shot('idle-1366');
  await question.fill('á' .repeat(1998)+'😊');
  assert.equal((await question.inputValue()).length,2000);
  assert.equal(await page.locator('#question-count').textContent(),'2000/2000');
  await question.press('End');await question.press('x');
  assert.equal((await question.inputValue()).length,2000);
  assert.ok((await question.boundingBox()).height<=162);
  await question.fill('á😊\nsegunda línea');
  assert.equal(await page.locator('#question-count').textContent(),'17/2000');
  await question.press('Shift+Enter');
  assert.match(await question.inputValue(),/\n$/);
  await question.dispatchEvent('keydown',{key:'Enter',isComposing:true});
  assert.equal(requests.filter(r=>r.path==='/api/query').length,0);
  await question.fill('espera catálogo');await question.press('Enter');
  await page.waitForFunction(()=>document.querySelector('#assistant-phase').dataset.phase==='processing');
  assert.equal(await question.getAttribute('readonly'),'');
  assert.equal(await page.locator('[data-question]:not(:disabled)').count(),0);
  await question.dispatchEvent('keydown',{key:'Enter',repeat:true});
  assert.equal(requests.filter(r=>r.path==='/api/query').length,1);
  await shot('consulting');
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
  assert.equal(await page.locator('#assistant-phase').getAttribute('data-phase'),'processing');
  await page.getByRole('button',{name:'Detener',exact:true}).click();await ready();
  assert.equal(await question.getAttribute('readonly'),null);
  await ask('¿Qué contiene el catálogo?');
  assert.equal(requests.filter(r=>r.path==='/api/voice/speak').length,0,'Mute blocks automatic synthesis');
  await ask('presentación técnica');
  const first=page.getByRole('button',{name:'Copiar respuesta 1',exact:true});
  await first.click();
  await page.waitForFunction(()=>document.querySelector('.history-turn [data-copy] svg path')?.getAttribute('d')==='m5 12 4 4L19 6');
  assert.equal(await page.locator('.history-turn .copy-status').textContent(),'');
  assert.match(await page.evaluate(()=>navigator.clipboard.readText()),/contiene una ficha/);
  assert.equal(await first.evaluate(el=>el===document.activeElement),true);
  await shot('history');
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('.history-turn [data-copy] svg path')?.getAttribute('d')==='M9 9h11v11H9z');
  const scroll=await page.locator('.chat-thread').evaluate(el=>el.scrollTop);
  const historySpeech=page.locator('.history-turn .reading-status');
  const cardHeight=()=>historySpeech.evaluate(node=>node.parentElement.getBoundingClientRect().height);
  const beforeReading=await cardHeight();
  let startSpeech,releaseSpeech;
  const preparing=new Promise(resolve=>{startSpeech=resolve;});
  await page.route('**/api/voice/speak',async route=>{startSpeech();await new Promise(resolve=>{releaseSpeech=resolve;});await route.continue();});
  await page.getByRole('button',{name:'Escuchar respuesta 1',exact:true}).click();
  await preparing;
  assert.match(await page.locator("#playback-announcement").textContent(),/Preparando lectura/);
  assert.equal(await historySpeech.textContent(), "");
  assert.equal(await historySpeech.getAttribute('role'),'status','Keep the accessible announcement');
  assert.equal(await historySpeech.evaluate(node=>getComputedStyle(node).display),'none');
  assert.ok(Math.abs(await cardHeight()-beforeReading)<1,'Preparation does not add a banner or extra space');
  releaseSpeech();

  await page.waitForFunction(()=>document.querySelector('#assistant-phase').dataset.phase==='speaking');
  await page.unroute('**/api/voice/speak');
  assert.match(await page.locator("#playback-announcement").textContent(),/Leyendo respuesta 1/);
  assert.equal(await historySpeech.textContent(), "");
  assert.equal(await historySpeech.evaluate(node=>getComputedStyle(node).display),'none');
  assert.ok(Math.abs(await cardHeight()-beforeReading)<1,'Playback does not add a banner or extra space');
  assert.equal(await page.locator('.chat-thread').evaluate(el=>el.scrollTop),scroll);
  await shot('historical-reading');
  assert.equal(await page.getByRole('button',{name:/^Detener/}).count(),1,'The active card alone offers stop while reading');
  assert.equal(await page.locator('#send').getAttribute('data-action'),'query','The composer retains its send icon during speech');
  assert.equal(await page.locator('.history-turn [data-speak]').first().getAttribute('data-playing'),'true');
  await page.getByRole('button',{name:'Detener',exact:true}).click();await ready();
  console.log('stopped first');
  assert.match(await page.locator('#playback-announcement').textContent(),/Lectura detenida/);
  assert.equal(await historySpeech.textContent(), '');
  await page.getByRole('button',{name:'Escuchar respuesta 1',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('#assistant-phase').dataset.phase==='speaking');
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();await ready();
  await shot('muted');
  const plays=requests.filter(r=>r.path==='/api/voice/speak');
  assert.equal(plays.at(-1).data.response_request_id,plays.at(-2).data.response_request_id);
  assert.notEqual(plays.at(-1).data.request_id,plays.at(-2).data.request_id);
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
  assert.equal(await page.locator('#assistant-phase').getAttribute('data-phase'),'ready');
  await ask('lectura larga');
  const segments=requests.filter(r=>r.path==='/api/voice/speak' && r.data.response_request_id===requests.filter(r=>r.path==='/api/query').at(-1).data.request_id);
  assert.ok(segments.length>1,'Long text uses several sequential audio operations');
  assert.deepEqual(segments.map(r=>r.data.segment_index),segments.map((_,i)=>i));
  assert.match(await page.locator('#answer-text').textContent(),/Último segmento conservado/);
  // Cancellation after a segment releases its lease cannot launch the next.
  let releaseBoundary;
  let boundaryReached;
  const boundary=new Promise(resolve=>{boundaryReached=resolve;});
  let pauseFinish=true;
  await page.route('**/api/voice/finish',async route=>{
    const response=await route.fetch();
    if(pauseFinish) {
      pauseFinish=false;
      boundaryReached();
      await new Promise(resolve=>{releaseBoundary=resolve;});
    }
    await route.fulfill({response}).catch(()=>{});
  });
  const boundaryStart=requests.filter(r=>r.path==='/api/voice/speak').length;
  await page.locator('#answer [data-speak]').click();
  await boundary;
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
  releaseBoundary();await ready();
  await page.unroute('**/api/voice/finish');
  assert.equal(requests.filter(r=>r.path==='/api/voice/speak').length,boundaryStart+1);
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
  // Clipboard denial keeps selectable text and local recovery instructions.
  await context.clearPermissions();
  await page.evaluate(()=>{navigator.clipboard.writeText=()=>Promise.reject(new Error('denied'));});
  await first.click();
  assert.match(await page.locator('.history-turn .copy-status').first().textContent(),/seleccionar el texto/);
  // UI-06 uses the same renderer for both current and retained cards.
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
  await ask('presentación técnica');
  assert.equal(await page.locator('#answer-text ul li').count(),2);
  assert.equal(await page.locator('#answer-text img, #answer-text script').count(),0);
  const external=page.locator('#answer-text a').filter({hasText:'Ejemplo'});
  assert.equal(await external.getAttribute('href'),'https://example.invalid/guia');
  assert.equal(await page.locator('#answer-text a').last().getAttribute('href'),'https://example.invalid/ruta');
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
  const currentReplay=page.locator('#answer [data-speak]');
  await currentReplay.click();
  await page.waitForFunction(()=>document.querySelector('#assistant-phase').dataset.phase==='speaking');
  await external.click();
  await page.getByRole('dialog',{name:'Abrir sitio externo',exact:true}).waitFor();
  assert.equal(await page.locator('#external-domain').textContent(),'example.invalid');
  await page.keyboard.press('Escape');
  assert.equal(await external.evaluate(el=>el===document.activeElement),true);
  assert.equal(await page.locator('#assistant-phase').getAttribute('data-phase'),'speaking','Cancel keeps audio');
  await external.click();
  await context.route('https://example.invalid/**',route=>route.fulfill({body:'Technical external page'}));
  const popup=context.waitForEvent('page');
  await page.getByRole('link',{name:'Abrir sitio',exact:true}).click();
  await (await popup).close();await ready();
  assert.equal(await page.locator('#answer').isVisible(),true);
  // Failures retain text, and mute cancels synthesis before a late WAV arrives.
  await page.route('**/api/voice/speak',route=>route.fulfill({status:503,json:{code:'service_unavailable',message:'technical unavailable'}}));
  await currentReplay.click();await ready();
  assert.match(await page.locator('#answer .reading-status').textContent(),/disponible en texto/);
  assert.equal(await page.locator('#answer .reading-status').evaluate(node=>getComputedStyle(node).clipPath),'none','Audio errors remain visible');
  await shot('voice-error');
  await page.unroute('**/api/voice/speak');
  let releasePreparation;
  await page.route('**/api/voice/speak',async route=>{
    await new Promise(resolve=>{releasePreparation=resolve;});
    await route.abort().catch(()=>{});
  });
  await currentReplay.click();
  await page.waitForFunction(()=>document.querySelector('#assistant-phase').dataset.phase==='preparing');
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
  releasePreparation?.();await ready();
  await page.unroute('**/api/voice/speak');
  // Bounded visible retention is independent of the two-turn RAG context.
  for(let i=0;i<33;i++) await ask('¿Qué contiene el catálogo?');
  assert.equal(await page.locator('[data-speak]').count(),32);
  assert.equal(await page.getByRole('button',{name:'Copiar respuesta 1',exact:true}).count(),0);
  assert.match(await page.locator('#history-limit').textContent(),/32/);
  await page.evaluate(()=>getSelection().removeAllRanges());
  // Responsive, reduced-motion and zoom checks use rendered content.
  for(const size of [{width:1920,height:1080},{width:1366,height:768},{width:390,height:844},{width:320,height:844}]) {
    await page.setViewportSize(size);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,`Reflow ${size.width}`);
    await shot(`history-${size.width}`);
  }
  await page.emulateMedia({reducedMotion:'reduce'});
  await question.fill('espera catálogo');await question.press('Enter');
  await page.waitForFunction(()=>document.querySelector('#assistant-phase').dataset.phase==='processing');
  assert.equal(await page.locator('#assistant-phase').evaluate(el=>getComputedStyle(el,'::before').animationName),'none');
  await page.getByRole('button',{name:'Detener',exact:true}).click();await ready();
  await page.setViewportSize({width:1366,height:768});
  await page.evaluate(()=>{document.documentElement.style.fontSize='200%';});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'200% zoom');
  const personalizeBox=await page.locator('#personalize').boundingBox();
  const phaseBox=await page.locator('#assistant-phase').boundingBox();
  assert.ok(personalizeBox.x+personalizeBox.width<=phaseBox.x || phaseBox.x+phaseBox.width<=personalizeBox.x
    || personalizeBox.y+personalizeBox.height<=phaseBox.y || phaseBox.y+phaseBox.height<=personalizeBox.y,'Zoom controls must not overlap');
  await shot('zoom-200');
  await page.evaluate(()=>{document.documentElement.style.fontSize='';});
  await page.getByRole('button',{name:'Terminar sesión',exact:true}).click();
  assert.equal(await page.locator('.history-turn').count(),0);
  assert.equal(await page.locator('#answer').isVisible(),false);
  assert.equal(await page.locator('#voice-mute').getAttribute('aria-pressed'),'false');
  await page.clock.install({time:new Date()});
  await page.route('**/api/sessions',async route=>{
    const result=await (await route.fetch()).json();
    result.expires_at=new Date(await page.evaluate(()=>Date.now()+40000)).toISOString();
    result.idle_timeout_seconds=40;
    await route.fulfill({json:result});
  });
  await page.route('**/api/voice/finish',async route=>{
    await route.fetch();
    await route.fulfill({status:204,headers:{'X-Kiosk-Expires-At':new Date(await page.evaluate(()=>Date.now()+40000)).toISOString()}});
  });
  // Keep every authoritative expiry consistent with this clock fixture,
  // including automatic activity renewal and the intro WAV response.
  await page.route('**/api/voice/intro',async route=>{
    const response=await route.fetch();
    await route.fulfill({response,headers:{...response.headers(),'X-Kiosk-Expires-At':new Date(await page.evaluate(()=>Date.now()+40000)).toISOString()}});
  });
  let renewalFails=false;
  await page.route('**/api/session-activity',async route=>{
    if(renewalFails) return route.fulfill({status:503,json:{message:'technical failure'}});
    await route.fetch();
    return route.fulfill({status:204,headers:{'X-Kiosk-Expires-At':new Date(await page.evaluate(()=>Date.now()+40000)).toISOString()}});
  });
  await page.getByRole('button',{name:'Personalizar asistente',exact:true}).click();
  await page.getByRole('button',{name:'Jaguar UPV',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('#assistant-phase').dataset.phase==='speaking');
  await ready();
  await page.clock.fastForward(11000);
  await page.locator('#idle').waitFor();
  assert.match(await page.locator('#idle-countdown').textContent(),/29 segundos/);
  await page.clock.setSystemTime(new Date(await page.evaluate(()=>Date.now()+5000)));
  await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  await page.waitForFunction(()=>document.querySelector('#idle-countdown').textContent.includes('24 segundos'));
  await shot('inactivity');
  renewalFails=true;
  await page.keyboard.press('Escape');
  await page.locator('#idle-error').getByText(/No se pudo ampliar/).waitFor();
  assert.equal(await page.locator('#idle').isVisible(),true);
  renewalFails=false;
  await page.keyboard.press('Escape');
  await page.locator('#idle').waitFor({state:'hidden'});
  await page.clock.fastForward(41000);
  assert.equal(await page.locator('#answer').isVisible(),false);
  assert.equal(await page.locator('#conversation-history').textContent(),'');
  // A new fixture session does not recover text/audio from the expired view.
  await page.request.post(origin+'/api/reset',{headers:{Origin:origin}});
  await page.getByRole('button',{name:'Personalizar asistente',exact:true}).click();
  await page.getByRole('button',{name:'Jaguar UPV',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('#assistant-phase').dataset.phase==='speaking');
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();await ready();
  const mutedIntros=requests.filter(r=>r.path==='/api/voice/intro').length;
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
  assert.equal(requests.filter(r=>r.path==='/api/voice/intro').length,mutedIntros,'Unmute never resumes intro');
  await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
  await page.getByRole('button',{name:'Personalizar asistente',exact:true}).click();
  await page.getByRole('button',{name:'Jaguar chibi',exact:true}).click();await ready();
  assert.equal(requests.filter(r=>r.path==='/api/voice/intro').length,mutedIntros,'Mute also blocks automatic introductions');
  await page.getByRole('button',{name:'Terminar sesión',exact:true}).click();
  // Finish clock-dependent handlers before navigation destroys their page context.
  await page.unrouteAll({behavior:'wait'});
  await page.route('**/api/health',async route=>{
    const data=await (await route.fetch()).json();
    await route.fulfill({json:{...data,voices:[],tts_ready:false}});
  });
  await page.reload();
  await page.waitForFunction(()=>document.querySelector('#voice-status').textContent.includes('La voz no está disponible'));
  assert.equal(await page.locator('#voice-mute').isDisabled(),true);
  assert.deepEqual(errors,[]);
  console.log('UI quick wins: keyboard, cards, historical replay, long queue, mute, clipboard, reflow OK');
} catch (error) {
  console.error(await page?.evaluate(() => ({phase:document.querySelector('#assistant-phase')?.textContent,
    main:document.querySelector('#status')?.textContent,intro:document.querySelector('#intro-status')?.textContent,
    reading:document.querySelector('.reading-status')?.textContent,send:document.querySelector('#send')?.textContent})));
  await page?.screenshot({path:'runtime/ui-quick-wins/failure.png'});
  throw error;
} finally {
  await browser?.close(); server.kill('SIGTERM');
}
