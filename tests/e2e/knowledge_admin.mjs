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
const server = spawn(process.env.KIOSK_PYTHON || (process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python"), [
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
  const page = await browser.newPage({viewport: {width: 1366, height: 900}});
  page.on("response", response => {
    if (response.status() >= 400) console.error(response.request().method(), new URL(response.url()).pathname,
                                               response.status(), response.request().headers().origin);
  });
  await page.goto(origin);
  assert.equal(await page.getByRole("link", {name: "Administración"}).count(), 0);
  await page.goto(origin + "/admin/");
  await page.getByLabel("Contraseña de administrador").fill(password);
  await page.getByRole("button", {name: "Iniciar sesión"}).click();
  await page.getByRole("heading", {name: "Documentos del kiosco"}).waitFor();
  const filters = page.getByRole("navigation", {name: "Estado de los documentos"});
  assert.deepEqual(await filters.getByRole("link").allTextContents(),
                   ["Todos", "Disponibles", "Con errores", "Deshabilitados"]);
  await page.waitForFunction(() => document.querySelector(".site-header .brand-logo")?.naturalWidth > 0);
  await page.getByRole("link", {name: "Agregar PDF"}).click();
  assert.equal(await page.locator('input[name="publisher"], input[name="source_url"]').count(), 0);
  await page.locator(".file-options summary").click();
  await page.getByLabel("Tema", {exact: true}).fill("Admisión");
  await page.getByLabel("Periodo", {exact: true}).fill("2026");
  const file = (name, payload) => ({
    name, mimeType: "application/pdf", buffer: Buffer.from(payload),
  });
  await page.getByLabel("Seleccionar archivos").setInputFiles([
    file("primero.pdf", "%PDF-1.7\nuno"),
    file("segundo.pdf", "%PDF-1.7\ndos"),
    file("duplicado.pdf", "%PDF-1.7\nuno"),
    file("invalido.pdf", "non-PDF"),
  ]);
  const drag = await page.evaluateHandle(() => {
    const transfer = new DataTransfer();
    transfer.items.add(new File(["%PDF-1.7"], "arrastrado.pdf", {type: "application/pdf"}));
    return transfer;
  });
  await page.locator("#drop-zone").dispatchEvent("drop", {dataTransfer: drag});
  await page.getByRole("button", {name: "Quitar arrastrado.pdf"}).click();
  assert.match(await page.locator("#upload-count").textContent(), /4 archivos/);
  if (process.env.KIOSK_ADMIN_UPLOAD_SCREENSHOT) {
    await page.screenshot({path: process.env.KIOSK_ADMIN_UPLOAD_SCREENSHOT});
  }
  await page.setViewportSize({width: 390, height: 844});
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
  if (process.env.KIOSK_ADMIN_MOBILE_SCREENSHOT) {
    await page.screenshot({path: process.env.KIOSK_ADMIN_MOBILE_SCREENSHOT, fullPage: true});
  }
  await page.getByRole("button", {name: "Enviar a procesamiento"}).click();
  await page.waitForURL("**/batches/*");
  await page.getByRole("link", {name: "primero.pdf"}).waitFor();
  await page.getByText("Este archivo ya está registrado").waitFor();
  await page.getByText("El archivo no tiene firma PDF").waitFor();
  await page.reload();
  await page.getByRole("link", {name: "segundo.pdf"}).waitFor();
  assert.match(await page.locator("#batch-progress").textContent(), /1 con error/);
  await page.getByRole("link", {name: "Documentos", exact: true}).click();
  await page.getByRole("link", {name: "Deshabilitados", exact: true}).click();
  await page.getByRole("heading", {name: "No hay documentos en esta vista"}).waitFor();
  if (process.env.KIOSK_ADMIN_SCREENSHOT) await page.screenshot({path: process.env.KIOSK_ADMIN_SCREENSHOT});
  const native = await browser.newPage({javaScriptEnabled: false});
  await native.goto(origin + "/admin/login");
  await native.getByLabel("Contraseña de administrador").fill(password);
  await native.getByRole("button", {name: "Iniciar sesión"}).click();
  await native.getByRole("link", {name: "Agregar PDF"}).click();
  await native.locator('input[name="files"]').setInputFiles(file("nativo.pdf", "%PDF-1.7\nnativo"));
  await native.getByRole("button", {name: "Enviar a procesamiento"}).click();
  await native.getByRole("link", {name: "nativo.pdf"}).waitFor();
  console.log("Identidad, filtros, carga múltiple, arrastre, eliminación, duplicados y vista móvil verificados.");
} finally {
  await browser?.close();
  server.kill();
  if (server.exitCode === null) await new Promise(resolve => server.once("exit", resolve));
  await rm(root, {recursive: true, force: true});
}
