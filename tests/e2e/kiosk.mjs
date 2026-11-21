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
  if (process.env.KIOSK_EXPECT_AVATAR === "1") {
    assert.equal(info.avatar_ready, true);
    await page.getByText("Personaje: LivLiv (livliv.ai)").waitFor();
  }

  if (info.avatars.some(({ id }) => id === "sora")) {
    const gallery = page.getByRole("group", { name: "Elige un personaje" });
    await gallery.getByRole("button", { name: "Sora", exact: true }).click();
    await page.getByText("Sora · LivLiv").waitFor();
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
    assert.equal(await gallery.getByRole("button", { name: "Sena", exact: true }).getAttribute("aria-pressed"), "true");
    assert.equal(await page.getByLabel("Encuadre").inputValue(), "portrait");
  }

  await page.getByRole("button", { name: "Probar voz", exact: true }).click();
  await page.getByRole("button", { name: "Detener muestra", exact: true }).waitFor();
  await page.getByText("Reproduciendo respuesta…").waitFor();
  await page.getByRole("button", { name: "Detener muestra", exact: true }).click();
  await page.getByText("Operación detenida.").waitFor();

  const question = page.getByRole("textbox", { name: "Tu pregunta" });
  await question.focus();
  assert.equal(await question.evaluate((el) => el.matches(":focus-visible")), true);
  await question.fill("¿Qué contiene el catálogo?");
  await page.getByRole("button", { name: "Consultar", exact: true }).click();
  await page.getByText(/contiene una ficha de prueba/).waitFor();
  assert.equal(await page.getByRole("link", { name: "Catálogo técnico" }).getAttribute("href"), "https://example.invalid/fixture");
  await mkdir("runtime/browser", { recursive: true });
  await page.screenshot({ path: "runtime/browser/desktop.png" });

  await page.getByText("Reproduciendo respuesta…").waitFor();
  await page.getByRole("button", { name: "Detener", exact: true }).click();
  await page.getByText("Operación detenida.").waitFor();
  await page.getByText(/contiene una ficha de prueba/).waitFor();

  await page.getByRole("button", { name: "Escuchar presentación" }).click();
  await page.getByText("Reproduciendo respuesta…").waitFor();
  await page.getByRole("button", { name: "Detener", exact: true }).click();
  await page.getByText("Operación detenida.").waitFor();

  await page.getByRole("button", { name: "Hablar", exact: true }).click();
  await page.getByText(/Escuchando/).waitFor();
  await page.waitForTimeout(realSpeech ? 3800 : 600);
  await page.getByRole("button", { name: "Terminar grabación" }).click();
  await page.getByText("Revisa la transcripción antes de consultar.").waitFor();
  if (realSpeech) {
    assert.match(await question.inputValue(), /cat[aá]logo/i);
  } else {
    assert.equal(await question.inputValue(), "¿Qué contiene el catálogo?");
  }

  await question.fill("catálogo espera");
  await page.getByRole("button", { name: "Consultar", exact: true }).click();
  await page.getByText("Consultando fuentes públicas…").waitFor();
  await page.getByRole("button", { name: "Nueva consulta" }).click();
  await question.waitFor();
  assert.equal(await question.inputValue(), "");
  assert.equal(await page.getByText(/contiene una ficha de prueba/).isVisible(), false);

  await page.getByRole("button", { name: "Terminar sesión" }).click();
  await page.getByRole("button", { name: "Terminar sesión" }).waitFor({ state: "hidden" });
  await page.setViewportSize({ width: 390, height: 844 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  await page.screenshot({ path: "runtime/browser/mobile.png" });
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
