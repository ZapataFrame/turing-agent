import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdir } from "node:fs/promises";
import { createInterface } from "node:readline";
import { chromium } from "playwright-core";

const python = process.env.KIOSK_PYTHON || (process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python");
const server = spawn(python, ["-m", "tests.e2e.fixture_server"], { stdio: ["ignore", "pipe", "inherit"] });
const stdout = createInterface({ input: server.stdout });
const origin = await Promise.race([
  once(stdout, "line").then(([line]) => line),
  once(server, "exit").then(([code]) => { throw new Error("Fixture server exited: " + code); }),
]);
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
let browser, page;
try {
  browser = await chromium.launch({
    executablePath: process.env.KIOSK_CHROMIUM,
    args: ["--enable-unsafe-swiftshader"],
  });
  const context = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
  page = await context.newPage();
  page.setDefaultTimeout(15000);
  const errors = [];
  const exterior = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.origin !== origin) exterior.push(url.href);
  });
  await page.goto(origin);
  const info = await (await page.request.get(origin + "/api/health")).json();
  if (process.env.KIOSK_EXPECT_AVATAR === "1") {
    assert.equal(info.avatar_ready, true, "Prepare the project avatars and LivLiv player before requiring real rendering");
    assert.deepEqual(info.avatars.map(({name}) => name), ["Jaguar chibi", "Jaguar UPV"]);
  }
  await page.getByRole("heading", { name: "¿En qué te puedo orientar?" }).waitFor();
  assert.match(await page.title(), /Universidad Politécnica de Victoria/);
  assert.equal(await page.locator(".masthead").count(), 0);
  assert.equal(await page.getByRole("link", { name: "Administración" }).count(), 0);
  assert.equal(await page.locator("#query-form input[type=checkbox],select,input[type=range],input[type=file]").count(), 0);
  assert.equal(await page.locator("input[type=checkbox]").count(), 1);
  assert.equal(await page.locator("#external-dialog #external-skip").count(), 1);
  assert.equal(await page.locator(".privacy").count(), 0);
  assert.equal(await page.locator("#stop,#query-form .feedback").count(), 0);
  assert.equal(await page.locator(".status-stack #status").count(), 1);
  assert.equal(await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue("--upv-primary").trim()), "#610e61");
  assert.equal(await page.getByRole("button", { name: "Reconocimiento local no disponible" }).isDisabled(), true);
  assert.doesNotMatch(info.introduction_text, /botón Hablar/);
  assert.equal(await page.evaluate(async () => (await navigator.permissions.query({ name: "microphone" })).state), "prompt");
  await context.grantPermissions(["clipboard-read", "clipboard-write"], { origin });
  const question = page.getByRole("textbox", { name: "Tu pregunta" });
  const mainStatus = page.locator("#status");
  const introStatus = page.locator("#intro-status");
  const phase = page.locator("#assistant-phase");
  const customize = page.getByRole("button", { name: "Personalizar asistente", exact: true });
  const dialog = page.getByRole("dialog", { name: "Elige un personaje" });
  const assistantJump = page.getByRole("link", { name: "Ver asistente" });
  assert.equal(await assistantJump.isVisible(), false);
  if (info.avatar_ready) {
    await page.locator("#avatar").waitFor();
    await customize.click();
    await dialog.waitFor();
    assert.equal(await dialog.locator("select,input").count(), 0);
    assert.equal(await dialog.locator("button[data-avatar-id]").count(), info.avatars.length);
    await page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    assert.equal(await customize.evaluate(el => el === document.activeElement), true);
    if (info.avatars.length > 1) {
      await customize.click();
      const next = info.avatars[1];
      const introRequest = page.waitForRequest(request => request.url().endsWith("/api/voice/intro"));
      await dialog.locator(`[data-avatar-id="${next.id}"]`).click();
      await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "speaking");
      assert.equal((await introRequest).postDataJSON().avatar_id, next.id);
      assert.equal((await introRequest).postDataJSON().voice_id, next.voice_id || "default");
      assert.equal(await page.locator("#answer-text").textContent(), next.introduction_text);
      await dialog.waitFor({ state: "hidden" });
      const speakingStage = await page.locator("#avatar").boundingBox();
      const speakingCanvas = await page.locator("#character").boundingBox();
      await page.getByRole("button", { name: "Detener", exact: true }).click();
      await introStatus.getByText("Presentación detenida.").waitFor();
      assert.deepEqual(await page.locator("#avatar").boundingBox(), speakingStage,
        "Los avisos al volver a reposo no deben redimensionar el escenario");
      assert.deepEqual(await page.locator("#character").boundingBox(), speakingCanvas,
        "El canvas debe conservar el mismo encuadre al hablar y al detenerse");
    }
  }
  await question.fill("¿Qué contiene el catálogo?");
  const submitted = page.waitForRequest(request => request.url().endsWith("/api/query"));
  await page.locator("#send").click();
  await submitted;
  assert.equal(await question.inputValue(), "", "El campo se vacía al enviar la consulta");
  await page.locator("#answer-text").getByText(/contiene una ficha de prueba/).waitFor();
  await page.waitForFunction(() => {
    const answer = document.querySelector("#answer").getBoundingClientRect();
    const thread = document.querySelector(".chat-thread").getBoundingClientRect();
    return answer.top >= thread.top - 1 && answer.top < thread.bottom;
  });
  await page.getByRole("button", { name: "Detener", exact: true }).waitFor();
  await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "speaking");
  assert.equal(await page.locator("#answer .reading-status").textContent(), "", "Automatic playback must not insert a reading label into the response");
  await page.getByRole("button", { name: "Detener", exact: true }).click();
  await page.locator("#playback-announcement").getByText("Lectura detenida.").waitFor({state:"attached"});
  const copyAnswer = page.locator("#copy-answer");
  await copyAnswer.focus();
  await copyAnswer.press("Enter");
  await page.waitForFunction(() => document.querySelector("#copy-answer svg path")?.getAttribute("d") === "m5 12 4 4L19 6");
  assert.equal(await page.evaluate(() => navigator.clipboard.readText()),
    (await page.locator("#answer-text").innerText()).trim());
  assert.equal(await copyAnswer.evaluate(button => document.activeElement === button), true);
  assert.equal(await page.locator("#sources").evaluate(el => el.open), false);
  assert.equal(await page.locator("#answer .answer-help a").getAttribute("href"), "tel:+528341711100");
  await page.locator("#sources summary").click();
  assert.equal(await page.locator("#citations a").isVisible(), true);
  await page.locator("#sources summary").click();
  assert.equal(await page.locator("#citations a").getAttribute("href"), origin + "/api/documents/1/original.pdf#page=1");
  await question.fill("¿Qué dice el catálogo?");
  await page.locator("#send").click();
  await page.locator("#answer-text").getByText(/contiene una ficha de prueba/).waitFor();
  await page.getByRole("button", { name: "Detener", exact: true }).waitFor();
  await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "speaking");
  await page.getByRole("button", { name: "Detener", exact: true }).click();
  await page.locator("#playback-announcement").getByText("Lectura detenida.").waitFor({state:"attached"});
  assert.equal(await page.locator("#conversation-history .question-bubble p").last().innerText(), "¿Qué contiene el catálogo?");
  assert.equal(await page.locator("#conversation-history .sources a").last().getAttribute("href"), origin + "/api/documents/1/original.pdf#page=1");
  assert.equal(await page.locator("#conversation-history [id]").count(), 0);
  assert.equal(await page.locator("#conversation-history button").count(), 2);
  await mkdir("runtime/browser", { recursive: true });
  await page.screenshot({ path: "runtime/browser/history.png" });
  await page.screenshot({ path: "runtime/browser/desktop.png" });
  assert.equal(await page.locator("#answer [data-speak] svg").count(), 1);
  assert.equal(await page.getByRole("button", { name: "Escuchar respuesta 2", exact: true }).count(), 1);
  await page.locator("#answer [data-speak]").click();
  await page.getByRole("button", { name: "Detener", exact: true }).waitFor();
  await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "speaking");
  const replayStage = await page.locator("#avatar").boundingBox();
  await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "ready");
  assert.deepEqual(await page.locator("#avatar").boundingBox(), replayStage,
    "El final natural del audio debe conservar el tamaño del personaje");
  await page.locator("#answer [data-speak]").click();
  await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "speaking");
  if (info.avatars.length > 1) {
    await page.getByRole("button", { name: "Detener", exact: true }).click();
    await page.locator("#playback-announcement").getByText("Lectura detenida.").waitFor({state:"attached"});
    await customize.click();
    const restarted = page.waitForResponse(response => response.url().endsWith("/api/session-command")
      && response.request().postDataJSON().command === "new_query");
    await dialog.locator(`[data-avatar-id="${info.avatars[0].id}"]`).click();
    const resetResponse = await restarted;
    const resetState = await resetResponse.json();
    assert.ok(resetState.generation_epoch > resetResponse.request().postDataJSON().generation_epoch);
    await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "speaking");
    assert.equal(await page.locator("#conversation-history").textContent(), "");
    assert.equal(await page.locator("#question-echo").textContent(), "");
    assert.equal(await question.inputValue(), "");
    assert.equal(await page.locator("#citations a").count(), 0);
    assert.equal(await page.locator("#answer-text").textContent(), info.avatars[0].introduction_text);
    await page.screenshot({ path: "runtime/browser/character-new-conversation.png" });
  }
  await page.getByRole("button", { name: "Terminar sesión" }).click();
  await page.waitForFunction(() => {
    const selected = document.querySelector('[data-avatar-id][aria-pressed="true"]');
    return !selected || document.querySelector('#welcome-introduction').textContent.length > 0;
  });
  const defaultAvatar = info.avatars?.[0];
  if (defaultAvatar) {
    await page.waitForFunction(expected => document.querySelector('#welcome-introduction').textContent === expected,
      defaultAvatar.introduction_text);
  }

  assert.equal(await page.locator("#conversation-history").textContent(), "");
  assert.equal(await page.locator("#question-echo").textContent(), "");
  assert.equal(await dialog.isVisible(), false);
  await question.fill("catálogo espera");
  await page.locator("#send").click();
  await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "processing");
  await page.getByRole("button", { name: "Nueva consulta" }).click();
  assert.equal(await question.inputValue(), "");
  assert.equal(await page.locator("#conversation-history").textContent(), "");
  await page.locator("#campus").click();
  await page.locator("#answer-text").getByText(/Nuevas Tecnologías 5902/).waitFor();
  await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "speaking");
  await page.getByRole("button", { name: "Detener", exact: true }).click();
  await page.getByRole("button", { name: "Ver ubicación general" }).click();
  await page.getByRole("heading", { name: "Ubicación general del campus" }).waitFor();
  const map = page.getByRole("link", { name: "Abrir mapa externo (requiere Internet)" });
  assert.match(await map.getAttribute("href"), /^https:\/\/www\.google\.com\/maps\?/);
  await page.locator("#sources summary").click();
  assert.match(await page.locator("#citations a").getAttribute("href"), /^https:\/\/sic\.gob\.mx\/ficha\.php/);
  await question.fill("¿Cuál es mi matrícula?");
  await page.locator("#send").click();
  await page.getByRole("heading", { name: "Información insuficiente" }).waitFor();
  assert.equal(await page.locator("#sources").isVisible(), false);
  await page.getByRole("button", { name: "Detener", exact: true }).waitFor();
  await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "speaking");
  await page.getByRole("button", { name: "Terminar sesión" }).click();
  assert.equal(await phase.textContent(), "Listo");
  await page.setViewportSize({ width: 390, height: 844 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  const consult = await page.locator("#send").boundingBox();
  assert.ok(consult.y + consult.height < 844);
  assert.ok((await question.boundingBox()).height >= 64);
  await page.screenshot({ path: "runtime/browser/mobile.png" });
  await assistantJump.click();
  assert.equal(await page.locator("#presentation-title").evaluate(el => el === document.activeElement), true);
  if (info.avatar_ready) {
    await question.fill("¿Qué contiene el catálogo?");
    await page.locator("#send").click();
    await page.waitForFunction(() => document.querySelector("#assistant-phase").dataset.phase === "speaking");
    const mobileStage = await page.locator("#avatar").boundingBox();
    await page.getByRole("button", { name: "Detener", exact: true }).click();
    await page.locator("#playback-announcement").getByText("Lectura detenida.").waitFor({state:"attached"});
    assert.deepEqual(await page.locator("#avatar").boundingBox(), mobileStage,
      "En móvil, los mensajes tampoco deben redimensionar al personaje");
    await copyAnswer.click();
    await page.waitForFunction(() => document.querySelector("#copy-answer svg path")?.getAttribute("d") === "m5 12 4 4L19 6");
      assert.equal(await page.evaluate(() => navigator.clipboard.readText()),
      (await page.locator("#answer-text").innerText()).trim());
    await page.getByRole("button", { name: "Terminar sesión" }).click();
    await customize.click();
    await dialog.waitFor();
    await page.screenshot({ path: "runtime/browser/characters-modal.png" });
    await page.getByRole("button", { name: "Cerrar personajes" }).click();
    {
      await page.route("**/avatar-model.livliv", route => route.abort());
      const failed = page.waitForEvent("requestfailed", request => request.url().endsWith(".livliv"));
      await page.reload();
      await failed;
      assert.equal(await page.locator("#avatar").isVisible(), false);
      await question.fill("¿Qué contiene el catálogo?");
      await page.locator("#send").click();
      await page.locator("#answer-text").getByText(/contiene una ficha de prueba/).waitFor();
    }
  }
  // Reload must replace this tab's old session without restoring visitor content.
  await question.fill("¿Qué contiene el catálogo?");
  await page.locator("#send").click();
  await page.locator("#answer-text").getByText(/contiene una ficha de prueba/).waitFor();
  const previousSession = await page.evaluate(() => JSON.parse(sessionStorage.getItem("upv-kiosk-session")));
  assert.deepEqual(Object.keys(previousSession).sort(), ["generation_epoch", "kiosk_id", "schema_version", "session_id"]);
  await page.reload();
  assert.equal(await page.locator("#answer").isVisible(), false);
  await question.fill("¿Qué contiene el catálogo?");
  await page.locator("#send").click();
  await page.locator("#answer-text").getByText(/contiene una ficha de prueba/).waitFor();
  assert.equal(await page.locator("#session-tools").isVisible(), true);
  assert.equal(await page.locator("#reset").isVisible(), false);
  const currentSession = await page.evaluate(() => JSON.parse(sessionStorage.getItem("upv-kiosk-session")));
  assert.notEqual(currentSession.session_id, previousSession.session_id);
  // Exercise the connected-mode presentation with simulated health/citation data.
  // Provider routing and extraction have separate HTTP integration tests.
  await page.getByRole("button", { name: "Terminar sesión" }).click();
  await page.route("**/api/health", async route => {
    const response = await route.fetch();
    const health = await response.json();
    await route.fulfill({ json: { ...health, web_search_enabled: true, web_search_configured: true } });
  });
  await page.route("**/api/query", async route => {
    const response = await route.fetch();
    const result = await response.json();
    result.citations = result.citations.map(({document_url, ...source}) => ({
      ...source, source_type: "public_web", origin: "web", site_name: "example.org",
      source_url: "https://example.org/consulted", consulted_at: "2026-11-30T16:00:00Z",
      source_location: "Contenido de la página web", title: "Página consultada de prueba",
    }));
    await route.fulfill({ json: result });
  });
  await page.reload();
  assert.equal(await page.locator("#web-notice").count(), 0);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  await question.fill("¿Qué contiene el catálogo?");
  await page.locator("#send").click();
  await page.locator("#answer-text").getByText(/contiene una ficha de prueba/).waitFor();
  await page.locator("#sources summary").click();
  const webLink = page.getByRole("link", { name: "Página consultada de prueba" });
  assert.equal(await webLink.getAttribute("href"), "https://example.org/consulted");
  assert.equal(await webLink.getAttribute("target"), "_blank");
  assert.match(await page.locator("#citations .source-meta").textContent(), /Fuente web · example.org.*Consultada:/);
  await page.screenshot({ path: "runtime/browser/web-sources-mobile.png" });
  await page.setViewportSize({ width: 1920, height: 1080 });
  await page.screenshot({ path: "runtime/browser/web-sources-desktop.png" });
  assert.deepEqual(errors, []);
  assert.deepEqual(exterior, []);
  console.log("Browser checks passed at 1920×1080 and 390×844, including session history and character dialog.");
} catch (error) {
  console.error(await page?.evaluate(() => ({phase:document.querySelector('#assistant-phase')?.textContent,
    main:document.querySelector('#status')?.textContent,intro:document.querySelector('#intro-status')?.textContent,
    reading:document.querySelector('.reading-status')?.textContent,send:document.querySelector('#send')?.textContent})));
  await page?.screenshot({path:'runtime/ui-quick-wins/failure.png'});
  throw error;
} finally {
  await browser?.close();
  server.kill();
  stdout.close();
}
