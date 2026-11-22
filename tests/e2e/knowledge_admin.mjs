import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {mkdtemp, rm, writeFile} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {chromium} from "playwright-core";

const root = await mkdtemp(join(tmpdir(), "upv-knowledge-e2e-"));
const password = "fixture-portal-password";
const port = Number(process.env.KIOSK_ADMIN_TEST_PORT || 18767);
const origin = "http://127.0.0.1:" + port;
const config = join(root, "kiosk.json");
await writeFile(config, JSON.stringify({listen_port: port, pdf_rag_root: join(root, "catalog"), top_k: 5}));
const server = spawn(process.env.KIOSK_PYTHON || ".venv/bin/python", [
  "-m", "apps.backend.server", "--config", config,
], {env: {...process.env, UPV_RAG_ADMIN_PASSWORD: password}, stdio: "inherit"});
let browser;
try {
  for (let tries = 0; ; tries++) {
    try {
      const response = await fetch(origin + "/admin/login");
      if (response.ok) break;
    } catch {}
    if (tries === 29 || server.exitCode !== null) throw new Error("Portal did not start");
    await new Promise(resolve => setTimeout(resolve, 200));
  }
  browser = await chromium.launch({executablePath: process.env.KIOSK_CHROMIUM, headless: true});
  const page = await browser.newPage();
  page.on("response", response => {
    if (response.status() >= 400) console.error(response.request().method(), new URL(response.url()).pathname,
                                               response.status(), response.request().headers().origin);
  });
  await page.goto(origin);
  await page.getByRole("link", {name: "Administración"}).click();
  await page.getByLabel("Contraseña de administrador").fill(password);
  await page.getByRole("button", {name: "Iniciar sesión"}).click();
  await page.getByRole("link", {name: "Agregar PDF"}).click();
  await page.locator('input[name="publisher"]').fill("Fuente técnica");
  await page.locator('input[name="source_url"]').fill("https://example.invalid/collection");
  const file = (name, payload) => ({
    name, mimeType: "application/pdf", buffer: Buffer.from(payload),
  });
  await page.getByLabel("Seleccionar archivos").setInputFiles([
    file("primero.pdf", "%PDF-1.7\nuno"),
    file("segundo.pdf", "%PDF-1.7\ndos"),
    file("duplicado.pdf", "%PDF-1.7\nuno"),
    file("invalido.pdf", "non-PDF"),
  ]);
  await page.getByRole("button", {name: "Enviar a procesamiento"}).click();
  await page.waitForURL("**/batches/*");
  await page.getByRole("link", {name: "primero.pdf"}).waitFor();
  await page.getByText("Este archivo ya está registrado").waitFor();
  await page.getByText("El archivo no tiene firma PDF").waitFor();
  await page.reload();
  await page.getByRole("link", {name: "segundo.pdf"}).waitFor();
  assert.match(await page.locator("#batch-progress").textContent(), /1 con error/);
  if (process.env.KIOSK_ADMIN_SCREENSHOT) await page.screenshot({path: process.env.KIOSK_ADMIN_SCREENSHOT});
  console.log("Inicio de sesión, carga múltiple, duplicado, error y persistencia verificados en navegador.");
} finally {
  await browser?.close();
  server.kill();
  if (server.exitCode === null) await new Promise(resolve => server.once("exit", resolve));
  await rm(root, {recursive: true, force: true});
}
