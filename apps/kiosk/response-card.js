import { renderText } from "/response-text.js";
import { icon } from "/icons.js";
// Cards hold references to session data; the DOM is never the turn store.
export function responseCard(root, turn, { current, link, speak, status }) {
  root.className = "answer";
  const heading = document.createElement("h2");
  heading.textContent = turn.heading;
  heading.tabIndex = -1;
  const text = document.createElement("div");
  text.className = "response";
  renderText(text, turn.text, link);
  const actions = document.createElement("nav");
  actions.className = "controls answer-actions";
  actions.setAttribute("aria-label", `Acciones de la respuesta ${turn.number || "actual"}`);
  function button(label, action, attribute) {
    const element = document.createElement("button");
    element.type = "button";
    element.className = "icon-button";
    element.append(icon({Copiar: "copy", Escuchar: "volume"}[label]));
    element.setAttribute("aria-label", `${label} respuesta ${turn.number || "actual"}`);
    element.title = element.getAttribute("aria-label");
    element.dataset[attribute] = "";
    element.addEventListener("click", action);
    actions.append(element);
    return element;
  }
  const copied = document.createElement("p");
  copied.className = "copy-status";
  copied.setAttribute("role", "status");
  let copyTimer;
  const copy = button("Copiar", async () => {
    try {
      await navigator.clipboard.writeText(turn.text);
      if (!copy.isConnected) return;
      clearTimeout(copyTimer);
      copy.replaceChildren(icon("check"));
      status("", "info", copied);
      copyTimer = setTimeout(() => copy.replaceChildren(icon("copy")), 2000);
    } catch {
      if (!root.isConnected) return;
      clearTimeout(copyTimer);
      copy.replaceChildren(icon("copy"));
      status("No se pudo copiar automáticamente. Puedes seleccionar el texto y copiarlo.", "error", copied);
      const range = document.createRange();
      range.selectNodeContents(text);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
    }
  }, "copy");
  const replay = turn.request_id || turn.announcement ? button("Escuchar", () => speak(turn), "speak") : null;
  const speech = document.createElement("p");
  speech.className = "feedback reading-status";
  speech.dataset.tone = "info";
  speech.setAttribute("role", "status");
  const sources = document.createElement("details");
  sources.className = "sources";
  const summary = document.createElement("summary");
  summary.textContent = "Ver fuentes";
  const citations = document.createElement("ul");
  citations.className = "citation-list";
  for (const source of turn.citations) {
    const anchor = link(source.title, source.document_url || source.source_url, { document: Boolean(source.document_url) });
    if (!anchor) continue;
    const item = document.createElement("li");
    const meta = document.createElement("span");
    meta.className = "source-meta";
    const origin = source.origin === "web" ? `Fuente web · ${source.site_name}`
      : source.fragment_id?.startsWith("fragment-web-") ? "Referencia pública" : "Documento local";
    const validity = { current: "Vigente", historical: "Fuente histórica", unknown: "Vigencia sin confirmar" };
    meta.textContent = [origin, source.publisher, validity[source.validity], source.source_location,
      source.origin === "web" ? `Consultada: ${source.consulted_at}` : null].filter(Boolean).join(" · ");
    item.append(anchor, meta);
    citations.append(item);
  }
  sources.append(summary, citations);
  sources.hidden = !citations.childElementCount;
  const help = document.createElement("p");
  help.className = "answer-help";
  help.append("¿Necesitas ayuda? Llama a la UPV: ");
  const phone = document.createElement("a");
  phone.href = "tel:+528341711100";
  phone.textContent = "(834) 171 1100";
  help.append(phone, ".");
  const header = document.createElement("div");
  header.className = "answer-header";
  header.append(heading, actions);
  const extraActions = document.createElement("nav");
  extraActions.className = "controls answer-extra";
  extraActions.setAttribute("aria-label", "Más opciones de la respuesta");
  root.replaceChildren(header, text, copied, speech, extraActions, sources);
  if (turn.response_kind !== "safety") root.append(help);
  root.setAttribute("aria-busy", "false");
  delete root.dataset.pendingRequest;
  if (current) {
    for (const [id, node] of Object.entries({"answer-heading": heading, "answer-text": text,
      "answer-actions": actions, "copy-answer": copy, "copy-status": copied, sources, citations})) node.id = id;
    root.setAttribute("aria-labelledby", "answer-heading");
  } else root.setAttribute("aria-label", `Respuesta ${turn.number}`);
  return { root, heading, text, actions, copy, copied, speech, replay, extraActions };
}
