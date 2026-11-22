"use strict";

const upload = document.querySelector("#upload");
if (upload) {
  const picker = upload.querySelector('input[type="file"]');
  const status = document.querySelector("#upload-status");
  const container = document.querySelector("#selected-files");
  const submit = upload.querySelector('button[type="submit"]');
  const maxFiles = Number(upload.dataset.maxFiles);
  const maxFile = Number(upload.dataset.maxFileMib) * 1024 ** 2;
  const maxRequest = Number(upload.dataset.maxRequestMib) * 1024 ** 2;
  const attached = [];

  function element(tag, text = "", className = "") {
    const node = document.createElement(tag);
    node.textContent = text;
    node.className = className;
    return node;
  }

  function synchronize() {
    const transfer = new DataTransfer();
    attached.forEach(({file}) => transfer.items.add(file));
    picker.files = transfer.files;
  }

  picker.addEventListener("change", () => {
    const issues = [];
    for (const file of picker.files) {
      if (attached.some(row => row.file.name === file.name && row.file.size === file.size &&
          row.file.lastModified === file.lastModified)) continue;
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        issues.push(file.name + " requiere un archivo PDF.");
        continue;
      }
      if (file.size > maxFile) {
        issues.push(file.name + " supera el límite por archivo.");
        continue;
      }
      if (attached.length >= maxFiles ||
          attached.reduce((sum, row) => sum + row.file.size, 0) + file.size > maxRequest) {
        issues.push("El envío alcanzó su límite. Puedes agregar más archivos al lote al terminar.");
        break;
      }
      const item = element("div", "", "upload-entry");
      item.append(element("strong", file.name));
      const remove = element("button", "Quitar");
      remove.type = "button";
      remove.setAttribute("aria-label", "Quitar " + file.name);
      item.append(remove);
      const detail = element("details");
      detail.append(element("summary", "Metadatos de " + file.name));
      const fields = element("div", "", "fields");
      const editor = {};
      for (const [name, label, type] of [
        ["title", "Título", "text"],
        ["publisher", "Entidad publicadora", "text"],
        ["source_url", "URL de procedencia", "url"],
        ["period", "Periodo descrito", "text"],
        ["topic", "Tema", "text"],
      ]) {
        const wrapper = element("label", label);
        const input = element("input");
        input.type = type;
        input.maxLength = type === "url" ? 2048 : 300;
        editor[name] = input;
        wrapper.append(input);
        fields.append(wrapper);
      }
      detail.append(fields);
      item.append(detail);
      const row = {file, editor};
      attached.push(row);
      remove.addEventListener("click", () => {
        attached.splice(attached.indexOf(row), 1);
        item.remove();
        synchronize();
        status.textContent = attached.length + " archivos seleccionados.";
        picker.focus();
      });
      container.append(item);
    }
    synchronize();
    status.textContent = [attached.length + " archivos seleccionados.", ...issues].join(" ");
  });

  upload.addEventListener("submit", async event => {
    event.preventDefault();
    const form = new FormData(upload);
    form.delete("files");
    form.append("file_metadata", JSON.stringify(attached.map(({editor}) =>
      Object.fromEntries(Object.entries(editor).map(([name, input]) => [name, input.value])))));
    attached.forEach(({file}) => form.append("files", file));
    submit.disabled = true;
    status.textContent = "Enviando documentos.";
    try {
      const response = await fetch(upload.action, {
        method: "POST", body: form, headers: {"Accept": "application/json"},
      });
      const result = await response.json();
      if (response.status === 401) {
        status.textContent = "Tu sesión terminó. Inicia sesión en otra pestaña para volver a enviar.";
        return;
      }
      if (response.ok) {
        location.assign(result.url);
        return;
      }
      status.textContent = result.error || "No se pudo iniciar el envío.";
    } catch {
      status.textContent = "Se interrumpió el envío. Consulta los lotes antes de reintentar.";
    } finally {
      submit.disabled = false;
    }
  });
}

const summary = document.querySelector(".batch-summary");
if (summary) {
  const list = document.querySelector("#batch-items");
  const progress = summary.querySelector("progress");
  const status = document.querySelector("#batch-progress");
  let latest;
  async function update() {
    try {
      const result = await fetch("/admin/batches/" + summary.dataset.batch + "/status");
      if (!result.ok) return;
      const data = await result.json();
      // Preserve selections and focused controls when updating the list.
      if (latest !== data.rows && !list.contains(document.activeElement)) {
        const selections = new Map([...list.querySelectorAll('input[name="jobs"]')]
          .map(input => [input.value, input.checked]));
        list.innerHTML = data.rows; // The server escapes text in every row.
        for (const input of list.querySelectorAll('input[name="jobs"]')) {
          if (selections.has(input.value)) input.checked = selections.get(input.value);
        }
        document.querySelector("#batch-retry").innerHTML = data.retry;
        latest = data.rows;
      }
      if (status.textContent !== data.summary) status.textContent = data.summary;
      progress.max = Math.max(data.total, 1);
      progress.value = data.finished;
    } catch {
      // Keep the latest successfully loaded status and let the next poll retry.
    }
  }
  update();
  window.setInterval(update, 4000);
}

const preview = document.querySelector("[data-preview]");
if (preview) {
  const showError = () => {
    preview.hidden = true;
    document.querySelector("[data-preview-error]").hidden = false;
  };
  preview.addEventListener("error", showError);
  if (preview.complete && !preview.naturalWidth) showError();
}
