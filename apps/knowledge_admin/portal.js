"use strict";

const upload = document.querySelector("#upload");
if (upload) {
  const picker = upload.querySelector('input[type="file"]');
  const drop = document.querySelector("#drop-zone");
  const count = document.querySelector("#upload-count");
  const status = document.querySelector("#upload-status");
  const issues = document.querySelector("#upload-issues");
  const list = document.querySelector("#selected-files");
  const submit = upload.querySelector('button[type="submit"]');
  const maxFiles = Number(upload.dataset.maxFiles);
  const maxFile = Number(upload.dataset.maxFileMib) * 1024 ** 2;
  const maxRequest = Number(upload.dataset.maxRequestMib) * 1024 ** 2;
  const format = new Intl.NumberFormat("es-MX", { maximumFractionDigits: 1 });
  const files = [];
  let sending = false;

  upload.classList.add("enhanced");
  count.hidden = false;
  drop.querySelector(".drag-hint").hidden = false;
  upload.querySelector(".file-options").hidden = false;
  upload.querySelector(".file-options fieldset").disabled = false;

  function element(tag, text, className) {
    const node = document.createElement(tag);
    node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function size(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 ** 2) return format.format(bytes / 1024) + " KiB";
    return format.format(bytes / 1024 ** 2) + " MiB";
  }

  function render() {
    const transfer = new DataTransfer();
    list.replaceChildren();
    let total = 0;
    for (const file of files) {
      transfer.items.add(file);
      total += file.size;
      const row = element("li", "", "upload-entry");
      const description = element("div", "");
      description.append(element("strong", file.name), element("small", size(file.size)));
      const remove = element("button", "Quitar", "quiet");
      remove.type = "button";
      remove.disabled = sending;
      remove.setAttribute("aria-label", "Quitar " + file.name);
      remove.addEventListener("click", () => {
        files.splice(files.indexOf(file), 1);
        issues.hidden = true;
        render();
        picker.focus();
      });
      row.append(description, remove);
      list.append(row);
    }
    picker.files = transfer.files;
    list.hidden = !files.length;
    upload.classList.toggle("has-files", files.length > 0);
    count.textContent = files.length ?
      files.length + (files.length === 1 ? " archivo" : " archivos") + " · " + size(total) :
      "Sin archivos seleccionados";
    submit.disabled = !files.length || sending;
  }

  function addFiles(selection) {
    if (sending) return;
    const notices = [];
    let total = files.reduce((sum, file) => sum + file.size, 0);
    if (maxFiles === 1 && selection.length === 1 && selection[0].name.toLowerCase().endsWith(".pdf") &&
        selection[0].size > 0 && selection[0].size <= maxFile) {
      files.length = 0;
      total = 0;
    }
    for (const file of selection) {
      if (files.some(row => row.name === file.name && row.size === file.size &&
          row.lastModified === file.lastModified)) continue;
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        notices.push(file.name + " no es un PDF.");
      } else if (!file.size || file.size > maxFile) {
        notices.push(file.name + (file.size ? " supera el límite por archivo." : " está vacío."));
      } else if (files.length >= maxFiles || total + file.size > maxRequest) {
        notices.push("El envío alcanzó su límite. Puedes agregar más archivos al lote después.");
        break;
      } else {
        files.push(file);
        total += file.size;
      }
    }
    issues.hidden = !notices.length;
    issues.textContent = notices.join(" ");
    status.hidden = true;
    render();
  }

  picker.addEventListener("change", () => addFiles([...picker.files]));
  for (const name of ["dragenter", "dragover"]) {
    drop.addEventListener(name, event => {
      if (!event.dataTransfer.types.includes("Files")) return;
      event.preventDefault();
      if (!sending) drop.classList.add("dragging");
    });
  }
  drop.addEventListener("dragleave", event => {
    if (!drop.contains(event.relatedTarget)) drop.classList.remove("dragging");
  });
  drop.addEventListener("drop", event => {
    event.preventDefault();
    drop.classList.remove("dragging");
    addFiles([...event.dataTransfer.files]);
  });

  upload.addEventListener("submit", async event => {
    event.preventDefault();
    if (sending || !files.length) return;
    const form = new FormData(upload);
    form.delete("files");
    for (const file of files) form.append("files", file);
    sending = true;
    picker.disabled = true;
    render();
    status.hidden = false;
    status.textContent = "Enviando documentos…";
    try {
      const response = await fetch(upload.action, {
        method: "POST", body: form, headers: {"Accept": "application/json"},
      });
      if (response.status === 401 || response.status === 403) {
        status.textContent = "Tu sesión terminó. Inicia sesión de nuevo antes de enviar.";
        return;
      }
      if (response.status === 413) {
        status.textContent = "El envío es demasiado grande. Quita algunos archivos e inténtalo de nuevo.";
        return;
      }
      const result = await response.json();
      if (response.ok) {
        location.assign(result.url);
        return;
      }
      status.textContent = result.error || "No se pudo iniciar el envío.";
    } catch {
      status.textContent = "Se interrumpió el envío. Consulta los lotes antes de reintentar.";
    } finally {
      sending = false;
      picker.disabled = false;
      render();
    }
  });

  render();
}

const summary = document.querySelector(".batch-summary");
if (summary) {
  const list = document.querySelector("#batch-items");
  const progress = summary.querySelector("progress");
  const status = document.querySelector("#batch-progress");
  let latest;
  let expired = false;
  async function update() {
    try {
      const result = await fetch("/admin/batches/" + summary.dataset.batch + "/status",
                                 {headers: {"Accept": "application/json"}});
      if (result.status === 401) {
        expired = true;
        status.textContent = "Tu sesión terminó. Actualiza la página para iniciar sesión.";
        return;
      }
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
    } finally {
      if (!expired && progress.value < progress.max) window.setTimeout(update, 4000);
    }
  }
  update();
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
