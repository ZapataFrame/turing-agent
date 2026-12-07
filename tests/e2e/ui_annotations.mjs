import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {createInterface} from 'node:readline';
import {mkdir} from 'node:fs/promises';
import {chromium} from 'playwright-core';
const output='runtime/ui-feedback';
await mkdir(output,{recursive:true});
const server=spawn('.venv/bin/python',['-m','tests.e2e.fixture_server'],{
  env:{...process.env,PYTHONDONTWRITEBYTECODE:'1',KIOSK_UI_FIXTURES:'1'},stdio:['ignore','pipe','inherit']});
const origin=(await once(createInterface({input:server.stdout}),'line'))[0];
let browser,page;
try {
  browser=await chromium.launch({executablePath:process.env.KIOSK_CHROMIUM,args:['--enable-unsafe-swiftshader']});
  const context=await browser.newContext({viewport:{width:1366,height:768}});
  page=await context.newPage();page.setDefaultTimeout(20000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.goto(origin);
  await page.waitForFunction(()=>!document.querySelector('#personalize').hidden);
  const field=page.getByRole('textbox',{name:'Tu pregunta'});
  const ready=()=>page.waitForFunction(()=>document.querySelector('#send').dataset.action==='query'&&!document.querySelector('#question').readOnly);
  const ask=async text=>{
    const response=page.waitForResponse(r=>r.url().endsWith('/api/query'));
    await field.fill(text);await field.press('Enter');await response;await ready();
  };
  const screenshot=name=>page.screenshot({path:`${output}/${name}.png`});
  assert.equal(await page.locator('#query-form #voice-mute,#query-form .composer-meta').count(),0);
  assert.equal(await page.locator('.presentation #voice-mute svg').count(),1);
  const customize=await page.locator('#personalize').boundingBox();
  const mute=await page.locator('#voice-mute').boundingBox();
  assert.ok(mute.y>=customize.y+customize.height,'Mute belongs below the avatar controls');
  assert.ok(mute.width>=44&&mute.height>=44);
  assert.equal(await page.locator('#question-count').evaluate(node=>node.closest('.question-field')!==null),true);
  assert.equal(await page.locator('#question-hint').evaluate(node=>getComputedStyle(node).clipPath),'inset(50%)');
  const available=await field.evaluate(node=>getComputedStyle(node).backgroundImage);
  assert.equal(available,'none');
  await screenshot('available-1366');
  const muteButton=page.locator('#voice-mute');
  const personalizeButton=page.locator('#personalize');
  const hint=()=>page.locator('#voice-tooltip').evaluate(node=>getComputedStyle(node).visibility);
  const personalizeHint=()=>page.locator('#personalize-tooltip').evaluate(node=>getComputedStyle(node).visibility);
  assert.equal(await personalizeButton.getAttribute('title'),null,'Personalize uses custom accessible tooltip');
  await personalizeButton.hover();assert.equal(await personalizeHint(),'visible');
  await muteButton.hover();assert.equal(await hint(),'visible');
  assert.equal(await muteButton.getAttribute('title'),null,'Avoid a second native tooltip');
  await muteButton.click();assert.equal(await hint(),'hidden','Activation dismisses the tooltip while still hovered and focused');
  assert.equal(await muteButton.evaluate(node=>node===document.activeElement),true,'Keep keyboard focus');
  await page.mouse.move(650,740);assert.equal(await hint(),'hidden','Pointer exit cannot leave a focused tooltip behind');
  await muteButton.hover();assert.equal(await hint(),'visible','A fresh hover can show the next action');
  await page.mouse.move(650,740);
  await muteButton.blur();await page.keyboard.press('Tab');
  await muteButton.focus();await page.keyboard.press('Tab');await page.keyboard.press('Shift+Tab');
  assert.equal(await hint(),'visible','Keyboard focus still offers help');
  await page.keyboard.press('Escape');assert.equal(await hint(),'hidden');
  await page.keyboard.press('Tab');await page.keyboard.press('Shift+Tab');
  assert.equal(await hint(),'visible');
  await page.keyboard.press('Space');assert.equal(await hint(),'hidden','Keyboard activation dismisses help');
  await muteButton.click();

  await page.emulateMedia({reducedMotion:'reduce'});
  let release,arrived;
  let seen=new Promise(resolve=>{arrived=resolve;});
  await page.route('**/api/query',async route=>{
    const response=await route.fetch();arrived();await new Promise(resolve=>{release=resolve;});
    await route.fulfill({response}).catch(()=>{});
  });
  await field.fill('¿Qué contiene el catálogo?');await field.press('Enter');await seen;
  await page.locator('.pending-answer').waitFor();
  assert.match(await page.locator('.pending-copy').textContent(),/Estoy revisando|Estoy consultando|Estoy preparando|Estoy terminando/);
  assert.equal(await page.locator('.typing-indicator__sprite').count(),1);
  assert.equal(await page.locator('.typing-indicator__track').evaluate(node=>getComputedStyle(node).animationName),'none');
  assert.equal(await page.locator('.typing-indicator__sprite').evaluate(node=>getComputedStyle(node).animationName),'none');
  assert.equal(await page.locator('#answer').getAttribute('aria-busy'),'true');
  assert.equal(await page.locator('#answer button').count(),0);
  assert.equal(await field.evaluate(node=>getComputedStyle(node).cursor),'not-allowed');
  assert.equal(await field.evaluate(node=>getComputedStyle(node).caretColor),'rgba(0, 0, 0, 0)');
  assert.equal(await page.locator('#question-lock').isVisible(),true);
  assert.equal(await page.locator('#send').isEnabled(),true);
  await page.evaluate(()=>{window.pendingAnswerNode=document.querySelector('#answer');});
  await screenshot('blocked-pending-1366');
  release();await ready();await page.unroute('**/api/query');
  assert.equal(await page.evaluate(()=>window.pendingAnswerNode===document.querySelector('#answer')),true,'Final content replaces the provisional card in the same node');
  assert.equal(await page.locator('.typing-indicator').count(),0);
  assert.equal(await page.locator('#answer').getAttribute('aria-busy'),'false');
  assert.equal(await page.locator('#answer > .answer-actions').count(),0);
  assert.equal(await page.locator('#answer .answer-header [data-copy] svg').count(),1);
  assert.equal(await page.locator('#answer .answer-header [data-speak] svg').count(),1);
  assert.equal(await page.evaluate(()=>[...document.querySelectorAll('#answer .answer-header button')].every(node=>node.textContent==='')),true);
  await ask('presentación técnica');
  assert.equal(await page.locator('.history-turn .answer-header [data-copy] svg').count(),1);
  assert.equal(await page.locator('.history-turn .answer-header [data-speak] svg').count(),1);
  const header=await page.locator('#answer .answer-header').boundingBox();
  const actions=await page.locator('#answer .answer-actions').boundingBox();
  assert.ok(actions.x+actions.width<=header.x+header.width+1);
  assert.ok(actions.y<header.y+header.height);
  await screenshot('icons-history-1366');
  // Errors and cancellation settle the placeholder without retaining fake answers.
  await page.route('**/api/query',route=>route.fulfill({status:503,json:{message:'No se pudo consultar. Inténtalo de nuevo.',code:'service_unavailable'}}));
  await ask('catálogo');
  assert.match(await page.locator('.pending-copy').textContent(),/No se pudo consultar/);
  assert.equal(await page.locator('.typing-indicator').count(),0);
  assert.equal(await field.getAttribute('readonly'),null);
  await page.unroute('**/api/query');
  for(const command of ['Detener','Nueva consulta','Terminar sesión']) {
    seen=new Promise(resolve=>{arrived=resolve;});
    await page.route('**/api/query',async route=>{
      const response=await route.fetch();arrived();await new Promise(resolve=>{release=resolve;});
      await route.fulfill({response}).catch(()=>{});
    });
    await field.fill('catálogo');await field.press('Enter');await seen;
    await page.getByRole('button',{name:command,exact:true}).click();
    release();await ready();await page.unroute('**/api/query');
    assert.equal(await page.locator('.typing-indicator').count(),0);
    if(command==='Detener') assert.match(await page.locator('.pending-copy').textContent(),/Consulta detenida/);
    else assert.equal(await page.locator('#answer').isVisible(),false);
  }
  // A failed stop receipt must also settle the local typing indicator.
  seen=new Promise(resolve=>{arrived=resolve;});
  await page.route('**/api/query',async route=>{
    const response=await route.fetch();arrived();await new Promise(resolve=>{release=resolve;});
    await route.fulfill({response}).catch(()=>{});
  });
  await page.route('**/api/session-command',route=>route.fulfill({status:503,json:{message:'Sin confirmación de detención',code:'service_unavailable'}}));
  await field.fill('catálogo');await field.press('Enter');await seen;
  await page.getByRole('button',{name:'Detener',exact:true}).click();release();await ready();
  assert.match(await page.locator('.pending-copy').textContent(),/No se pudo confirmar la detención/);
  assert.equal(await page.locator('.typing-indicator').count(),0);
  await page.unroute('**/api/query');await page.unroute('**/api/session-command');
  await page.getByRole('button',{name:'Terminar sesión',exact:true}).click();
  for(const viewport of [{width:1920,height:1080},{width:390,height:844},{width:320,height:844}]) {
    await page.setViewportSize(viewport);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    await screenshot(`available-${viewport.width}`);
  }
  assert.deepEqual(errors,[]);
  console.log('Annotations: icon actions, mute placement, solid input, pending replacement, reduced motion, errors, cancellation and stale responses OK');
} catch(error) {
  await page?.screenshot({path:`${output}/failure.png`});throw error;
} finally {await browser?.close();server.kill('SIGTERM');}
