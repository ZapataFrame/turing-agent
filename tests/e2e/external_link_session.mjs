import assert from 'node:assert/strict';
import {chromium} from 'playwright-core';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {createInterface} from 'node:readline';
const python=process.env.KIOSK_PYTHON || '.venv/bin/python';
const server=spawn(python,['-m','tests.e2e.fixture_server'],{stdio:['ignore','pipe','inherit']});
const stdout=createInterface({input:server.stdout});let browser;
try {
 const [origin]=await once(stdout,'line');
 browser=await chromium.launch({executablePath:process.env.KIOSK_CHROMIUM,args:['--enable-unsafe-swiftshader']});
 const context=await browser.newContext();
 await context.route('https://**/*',route=>route.fulfill({body:'External destination fixture'}));
 const page=await context.newPage();
 await page.goto(origin);
 await page.getByRole('button',{name:'Silenciar voz',exact:true}).click();
 async function ask(){
  await page.locator('#question').fill('¿Dónde se encuentra la UPV?');
  await page.locator('#send').click();
  await page.locator('#answer-text').getByText(/Nuevas Tecnologías/).waitFor();
  await page.locator('#sources summary').click();
 }
 const session=()=>page.evaluate(()=>JSON.parse(sessionStorage.getItem('upv-kiosk-session')).session_id);
 async function openExternal(button){
  const popup=page.waitForEvent('popup');await button.click();await (await popup).close();
 }
 await ask();const first=await session();
 await page.locator('#citations a').first().click();
 await page.locator('#external-skip').check();
 await openExternal(page.locator('#external-open'));
 await page.locator('#external-dialog').waitFor({state:'hidden'});
 await openExternal(page.locator('#citations a').first());
 assert.equal(await page.locator('#external-dialog').isVisible(),false,'Preference applies in its original session');
 await page.getByRole('button',{name:'Nueva consulta',exact:true}).click();
 await ask();assert.notEqual(await session(),first);
 await page.locator('#citations a').first().click();
 await page.locator('#external-dialog').waitFor({state:'visible'});
 assert.equal(await page.locator('#external-skip').isChecked(),false,'New sessions require confirmation again');
 await page.locator('#external-cancel').click();
 await page.locator('#external-dialog').waitFor({state:'hidden'});
 console.log('External links: preference stays within a session and resets on Nueva consulta; no real external traffic.');
} finally {await browser?.close();server.kill();stdout.close();}
