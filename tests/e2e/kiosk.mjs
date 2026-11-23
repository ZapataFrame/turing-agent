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
let browser;
const realAudio = process.env.KIOSK_TEST_AUDIO;
const realSpeech = Boolean(process.env.KIOSK_REAL_STT_URL);
try {
  browser = await chromium.launch({
    executablePath: process.env.KIOSK_CHROMIUM,
    args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--enable-unsafe-swiftshader",
           ...(realAudio ? ["--use-file-for-fake-audio-capture=" + realAudio] : [])],
  });
  const context = await browser.newContext({ viewport: { width: 1920, height: 1080 }, permissions: ["microphone"] });
  const page = await context.newPage();
  page.setDefaultTimeout(realSpeech ? 75000 : 15000);
  const errors = [];
  const exterior = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.origin !== origin) exterior.push(url.href);
  });
  await page.goto(origin);
  const info = await (await page.request.get(origin + "/api/health")).json();
  await page.getByRole("heading", { name: "¿En qué te puedo orientar?" }).waitFor();
  assert.match(await page.title(), /Universidad Politécnica de Victoria/);
  await page.waitForFunction(() => document.querySelector(".masthead .brand-logo")?.naturalWidth > 0);
  assert.equal(await page.evaluate(() =>
    getComputedStyle(document.documentElement).getPropertyValue("--upv-primary").trim()), "#610e61");
  const assistantJump = page.getByRole("link", { name: "Ver asistente" });
  assert.equal(await assistantJump.isVisible(), false);
  if (process.env.KIOSK_EXPECT_AVATAR === "1") {
    assert.equal(info.avatar_ready, true);
    await page.getByText("Personaje: LivLiv (livliv.ai)").waitFor();
    assert.ok((await page.locator("#character").boundingBox()).height >= 400);
  }

  const settings = page.locator("#presentation-settings");
  const customize = settings.locator("summary").first();
  const mainStatus = page.locator("#query-form").getByRole("status");
  const sampleStatus = page.locator("#sample-status");
  const introStatus = page.locator("#intro-status");
  const phase = page.locator("#assistant-phase");
  await customize.waitFor();
  await page.locator("#active-voice").getByText(info.voices[0].name, { exact: true }).waitFor();
  assert.equal(await settings.evaluate((el) => el.open), false);
  await customize.focus();
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Probar voz", exact: true }).waitFor();
  if (info.avatars.some(({ id }) => id === "sora")) {
    const gallery = page.getByRole("group", { name: "Elige un personaje" });
    await gallery.getByRole("button", { name: "Sora", exact: true }).click();
    await page.getByText("Sora · LivLiv").waitFor();
    assert.equal(await gallery.getByRole("button", { name: "Sora" }).getAttribute("aria-pressed"), "true");
    const freshQuery = page.waitForResponse((response) => response.url().endsWith("/api/session-command"));
    await page.getByRole("button", { name: "Nueva consulta" }).click();
    assert.equal((await freshQuery).ok(), true);
    assert.equal(await gallery.getByRole("button", { name: "Sora" }).getAttribute("aria-pressed"), "true");
    await page.getByText("Más ajustes").click();
    await page.getByLabel("Encuadre").selectOption("face");
    const file = page.getByLabel("Cargar un personaje LivLiv");
    await file.setInputFiles("runtime/avatars/k01.livliv");
    await page.getByText("Personaje importado durante esta sesión.").waitFor();
    await file.setInputFiles({ name: "invalid.livliv", mimeType: "application/octet-stream", buffer: Buffer.from("invalid") });
    await page.getByText("No se pudo cargar ese personaje.").waitFor();
    assert.equal(await gallery.locator('[aria-pressed="true"]').count(), 0);
    await page.getByRole("button", { name: "Terminar sesión" }).click();
    await page.getByText("Personaje: LivLiv (livliv.ai)").waitFor();
    assert.equal(await settings.evaluate((el) => el.open), false);
    await customize.click();
    assert.equal(await gallery.getByRole("button", { name: "Sena", exact: true }).getAttribute("aria-pressed"), "true");
    await page.getByText("Más ajustes").click();
    assert.equal(await page.getByLabel("Encuadre").inputValue(), "portrait");
  }

  await page.getByRole("button", { name: "Probar voz", exact: true }).click();
  await page.getByRole("button", { name: "Detener muestra", exact: true }).waitFor();
  await sampleStatus.getByText("Reproduciendo muestra…").waitFor();
  assert.equal(await phase.textContent(), "Hablando");
  await page.getByRole("button", { name: "Detener muestra", exact: true }).click();
  await sampleStatus.getByText("Muestra detenida.").waitFor();
  assert.equal(await phase.textContent(), "En espera");
  assert.equal(await page.getByRole("button", { name: "Probar voz" }).evaluate((el) => el === document.activeElement), true);
  await customize.click();

  const question = page.getByRole("textbox", { name: "Tu pregunta" });
  await question.focus();
  assert.equal(await question.evaluate((el) => el.matches(":focus-visible")), true);
  await question.fill("¿Qué contiene el catálogo?");
  await page.getByRole("button", { name: "Consultar", exact: true }).click();
  await page.getByText(/contiene una ficha de prueba/).waitFor();
  const sources = page.getByRole("region", { name: "Fuentes de la respuesta" });
  assert.equal(await sources.getByRole("link", { name: "Catálogo técnico" }).getAttribute("href"), "https://example.invalid/fixture");
  await sources.getByText("Fixture de navegador · Vigencia sin confirmar").waitFor();

  await mainStatus.getByText("Leyendo respuesta…").waitFor();
  assert.equal(await page.getByRole("button", { name: "Escuchar respuesta" }).isDisabled(), true);
  await page.getByRole("button", { name: "Detener", exact: true }).click();
  await mainStatus.getByText("Lectura detenida.").waitFor();
  await page.getByText(/contiene una ficha de prueba/).waitFor();
  await page.getByRole("button", { name: "Escuchar respuesta", exact: true }).click();
  await mainStatus.getByText("Leyendo respuesta…").waitFor();
  await page.getByRole("button", { name: "Detener", exact: true }).click();
  await mainStatus.getByText("Lectura detenida.").waitFor();
  await mkdir("runtime/browser", { recursive: true });
  await page.screenshot({ path: "runtime/browser/desktop.png" });

  await page.getByRole("button", { name: "Escuchar presentación" }).click();
  await introStatus.getByText("Reproduciendo presentación…").waitFor();
  await page.getByRole("button", { name: "Detener presentación" }).click();
  const introStopped = introStatus.getByText("Presentación detenida.");
  await introStopped.waitFor();

  let phaseAtTranscription;
  await page.route("**/api/voice/transcribe", async (route) => {
    phaseAtTranscription = await phase.textContent();
    await route.continue();
  }, { times: 1 });
  await page.getByRole("button", { name: "Hablar", exact: true }).click();
  await mainStatus.getByText(/Escuchando/).waitFor();
  assert.equal(await phase.textContent(), "Escuchando");
  await page.waitForTimeout(realSpeech ? 3800 : 600);
  await page.getByRole("button", { name: "Terminar grabación" }).click();
  await mainStatus.getByText("Revisa la transcripción antes de consultar.").waitFor();
  assert.equal(phaseAtTranscription, "Transcribiendo");
  assert.equal(await question.evaluate((el) => el === document.activeElement && !el.readOnly), true);
  if (realSpeech) {
    assert.match(await question.inputValue(), /cat[aá]logo/i);
  } else {
    assert.equal(await question.inputValue(), "¿Qué contiene el catálogo?");
  }
  await introStopped.waitFor({ state: "hidden", timeout: 6500 });
  assert.equal(await mainStatus.textContent(), "Revisa la transcripción antes de consultar.");

  await question.fill("catálogo espera");
  await page.getByRole("button", { name: "Consultar", exact: true }).click();
  await page.getByText("Consultando fuentes públicas…").waitFor();
  assert.equal(await phase.textContent(), "Consultando");
  await page.getByRole("button", { name: "Nueva consulta" }).click();
  await question.waitFor();
  assert.equal(await question.inputValue(), "");
  assert.equal(await page.getByText(/contiene una ficha de prueba/).isVisible(), false);
  await page.getByLabel("Leer respuestas en voz alta").uncheck();
  await question.fill("¿Cuál es mi matrícula?");
  await page.getByRole("button", { name: "Consultar", exact: true }).click();
  await page.getByRole("heading", { name: "Información insuficiente" }).waitFor();
  assert.equal(await sources.isVisible(), false);

  await customize.click();
  await page.getByRole("button", { name: "Probar voz", exact: true }).click();
  await sampleStatus.getByText("Reproduciendo muestra…").waitFor();
  await page.getByRole("button", { name: "Detener muestra", exact: true }).click();
  await sampleStatus.getByText("Muestra detenida.").waitFor();
  await page.getByRole("button", { name: "Escuchar respuesta", exact: true }).click();
  await mainStatus.getByText("Leyendo respuesta…").waitFor();

  await page.getByRole("button", { name: "Terminar sesión" }).click();
  await page.getByRole("button", { name: "Terminar sesión" }).waitFor({ state: "hidden" });
  assert.equal(await phase.textContent(), "En espera");
  assert.equal(await sampleStatus.textContent(), "");
  await page.setViewportSize({ width: 390, height: 844 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  const consult = await page.getByRole("button", { name: "Consultar", exact: true }).boundingBox();
  const topics = await page.getByRole("heading", { name: "Consultas rápidas" }).boundingBox();
  assert.ok(consult.y + consult.height < topics.y && consult.y + consult.height < 844);
  await page.screenshot({ path: "runtime/browser/mobile.png" });
  await assistantJump.click();
  const assistantHeading = page.getByRole("heading", { name: "Asistente virtual" });
  assert.equal(await assistantHeading.evaluate((el) => el === document.activeElement), true);
  if (process.env.KIOSK_EXPECT_AVATAR === "1") {
    assert.ok((await page.locator("#character").boundingBox()).height >= 300);
  }
  if (info.avatar_ready && !realSpeech) {
    await page.route("**/avatar-model.livliv", (route) => route.abort());
    const failedAsset = page.waitForEvent("requestfailed", (request) => request.url().endsWith(".livliv"));
    await page.reload();
    await failedAsset;
    assert.equal(await page.locator("#avatar").isVisible(), false);
    await question.fill("¿Qué contiene el catálogo?");
    await page.getByRole("button", { name: "Consultar", exact: true }).click();
    await page.getByText(/contiene una ficha de prueba/).waitFor();
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(exterior, []);
  console.log("Browser checks passed at 1920×1080 and 390×844.");
} finally {
  await browser?.close();
  server.kill();
  stdout.close();
}
