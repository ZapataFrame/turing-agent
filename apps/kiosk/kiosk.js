import { Avatar } from "/avatar.js";

const byId = (id) => document.getElementById(id);
const ui = Object.fromEntries(
  ["session-tools", "new", "end", "campus", "answer", "answer-heading", "answer-text",
   "answer-actions", "copy-answer", "copy-status", "sources", "citations", "query-form", "question", "send",
   "status", "retry", "reset", "idle", "extend", "avatar", "credit",
   "preview-notice", "personalize", "character-dialog", "close-characters",
   "avatar-grid", "avatar-feedback", "intro-status", "assistant-jump",
   "assistant-phase", "question-bubble", "question-echo", "conversation-history", "welcome-introduction"]
    .map((id) => [id, byId(id)])
);
const avatar = new Avatar(ui.avatar, ui.credit);
const state = { health: null, session: null, work: null, changing: false, last: null };
const headings = {
  answered: "Respuesta", no_evidence: "Información insuficiente",
  needs_clarification: "Orientación", conflict: "Fuentes por contrastar"
};
const sourceValidity = {
  current: "Vigente", historical: "Fuente histórica",
  unknown: "Vigencia sin confirmar", unconfirmed: "Estimación no confirmada"
};
const assistantPhases = {
  ready: "Listo", processing: "Consultando", preparing: "Preparando voz", speaking: "Hablando"
};
const stoppedMessages = {
  query: "Consulta detenida.", speech: "Lectura detenida.",
  intro: "Presentación detenida.", sample: "Muestra detenida."
};
const feedbackTimers = new Map();
let audioContext, noticeTimer, expiryTimer;
let activeAvatar, avatarChange = 0, selectedVoice = "default";

let avatarCatalogUnlocked = false;

function visibleAvatars(choices) {
  const featured = state.health?.featured_avatar_ids;
  return !featured?.length || avatarCatalogUnlocked
    ? choices : choices.filter(({ id }) => featured.includes(id));
}

function initialAvatar() {
  const choices = state.health?.avatars || [];
  const featured = state.health?.featured_avatar_ids;
  return featured?.length
    ? featured.map((id) => choices.find((item) => item.id === id)).find(Boolean) : choices[0];
}

function status(text, tone = "info", feedback = ui.status, duration = 0) {
  clearTimeout(feedbackTimers.get(feedback));
  feedbackTimers.delete(feedback);
  feedback.dataset.tone = tone;
  feedback.textContent = text;
  if (duration) feedbackTimers.set(feedback, setTimeout(() => status("", "info", feedback), duration));
}

function assistantPhase(phase) {
  const badge = ui["assistant-phase"];
  if (badge.dataset.phase === phase) return;
  badge.dataset.phase = phase;
  badge.textContent = assistantPhases[phase];
  avatar.state(phase);
}

function playbackFeedback(kind) {
  return ui[`${kind}-status`] ?? ui.status;
}

function selectAvatarVoice(id) {
  const voiceId = state.health?.avatars?.find((item) => item.id === id)?.voice_id;
  selectedVoice = state.health?.voices?.some((item) => item.id === voiceId) ? voiceId : "default";
}

async function api(path, { json, signal, body, headers, post = false } = {}) {
  const response = await fetch(path, {
    method: post || json || body ? "POST" : "GET", signal: signal ?? AbortSignal.timeout(8000),
    headers: json ? { "Content-Type": "application/json" } : headers,
    body: json ? JSON.stringify(json) : body,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw Object.assign(new Error(error.message || "El servicio local no respondió. Inténtalo de nuevo."), error);
  }
  return response;
}

function controls() {
  const active = Boolean(state.work);
  const locked = active || state.changing;
  ui["session-tools"].hidden = !state.session;
  ui.new.disabled = ui.end.disabled = state.changing;
  ui.send.disabled = state.changing;
  ui.send.type = active ? "button" : "submit";
  ui.send.textContent = active ? "Detener" : "Consultar";
  ui.send.dataset.action = active ? "stop" : "query";
  ui.question.readOnly = locked;
  const hasAvatars = Boolean(state.health?.avatar_ready);
  ui["assistant-jump"].hidden = ui.personalize.hidden = !hasAvatars;
  ui.personalize.disabled = locked;
  for (const card of ui["avatar-grid"].querySelectorAll("button")) card.disabled = locked;
  const replay = ui["answer-actions"].querySelector("[data-speak]");
  if (replay) replay.disabled = locked;
}

function archiveTurn() {
  if (ui["question-bubble"].hidden && ui.answer.hidden) return;
  const turn = document.createElement("div");
  turn.className = "history-turn";
  for (const original of [ui["question-bubble"], ui.answer]) {
    if (original.hidden) continue;
    const copy = original.cloneNode(true);
    // Only the latest answer can be replayed by the backend. Keep historical
    // text and source links, without stale action buttons or duplicate IDs.
    copy.querySelector(".copy-control")?.remove();
    copy.querySelectorAll("button").forEach((button) => button.remove());
    for (const element of [copy, ...copy.querySelectorAll("*")]) {
      element.removeAttribute("id");
      element.removeAttribute("aria-labelledby");
      element.removeAttribute("tabindex");
    }
    turn.append(copy);
  }
  ui["conversation-history"].append(turn);
}

function clearAnswer() {
  ui["question-bubble"].hidden = true;
  ui["question-echo"].textContent = "";
  ui.answer.hidden = true;
  ui.sources.hidden = true;
  ui.sources.open = false;
  ui["answer-text"].textContent = "";
  status("", "info", ui["copy-status"]);
  ui.citations.replaceChildren();
  ui["answer-actions"].replaceChildren();
}

function clearQuery() {
  state.last = null;
  ui["conversation-history"].replaceChildren();
  clearAnswer();
  ui.question.value = "";
  status("");
  status("", "info", ui["intro-status"]);
}

function introductionText() {
  const id = activeAvatar || initialAvatar()?.id;
  return state.health?.avatars?.find((item) => item.id === id)?.introduction_text
    || state.health?.introduction_text || "Hola. Soy el asistente del kiosco de la UPV.";
}

function updateWelcome() {
  ui["welcome-introduction"].textContent = introductionText();
}

function resetView({ restoreAvatar = true } = {}) {
  clearQuery();
  avatarCatalogUnlocked = false;
  renderAvatarCatalog(state.health?.avatars || []);
  selectedVoice = "default";
  ui["character-dialog"].close();
  avatar.frame(false);
  ui["avatar-feedback"].textContent = "";
  const primary = initialAvatar();
  if (restoreAvatar && (activeAvatar !== primary?.id || avatar.pending)) {
    avatar.dispose();
    activeAvatar = undefined;
    updateAvatarSelection();
    if (primary) void showAvatar(primary.id);
  } else if (restoreAvatar && primary) {
    selectAvatarVoice(primary.id);
  }
  updateWelcome();
}

function setExpiry(value) {
  clearTimeout(noticeTimer);
  clearTimeout(expiryTimer);
  ui.idle.hidden = true;
  if (!value || state.work) return;
  const remaining = Date.parse(value) - Date.now();
  noticeTimer = setTimeout(() => { ui.idle.hidden = !state.session; }, Math.max(0, remaining - 15000));
  expiryTimer = setTimeout(() => {
    cancelLocal();
    state.session = null;
    resetView();
    controls();
    ui.idle.hidden = true;
    status("La sesión terminó por inactividad. Puedes iniciar otra consulta.", "warning");
  }, Math.max(0, remaining));
}

function refreshExpiry(response) {
  const expiry = response.headers.get("X-Kiosk-Expires-At");
  if (expiry && state.session) {
    state.session.expires_at = expiry;
    setExpiry(expiry);
  }
}

async function health({ retryAvatar = false } = {}) {
  try {
    state.health = await (await api("/api/health")).json();
    ui["preview-notice"].hidden = !state.health.preview_corpus;
    updateWelcome();
    const avatars = state.health.avatars || [];
    renderAvatarCatalog(avatars);
    selectAvatarVoice(activeAvatar);
    const primary = initialAvatar();
    if (primary && (!avatar.player?.model || retryAvatar)) void showAvatar(primary.id);
    if (!state.session && !state.work) {
      status(!state.health.evidence_ready ? "El catálogo de documentos aún no está listo."
        : !state.health.ollama_ready ? "El modelo local no está disponible. Espera a que se restablezca el servicio." : "", "warning");
    }
    ui.retry.hidden = state.health.evidence_ready && state.health.ollama_ready;
  } catch {
    state.health = null;
    ui.retry.hidden = false;
    status("El servicio local no está disponible. Reintenta la conexión.", "error");
  }
  controls();
}

function renderAvatarCatalog(choices) {
  const cards = visibleAvatars(choices).map(({ id, name, thumbnail }) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "avatar-card";
    card.dataset.avatarId = id;
    const preview = document.createElement(thumbnail ? "img" : "span");
    if (thumbnail) {
      preview.src = thumbnail;
      preview.loading = "lazy";
      preview.decoding = "async";
      preview.alt = "";
      preview.width = 768;
      preview.height = 576;
    } else {
      preview.className = "avatar-placeholder";
      preview.textContent = name.slice(0, 1);
      preview.setAttribute("aria-hidden", "true");
    }
    const label = document.createElement("span");
    label.textContent = name;
    card.append(preview, label);
    return card;
  });
  ui["avatar-grid"].replaceChildren(...cards);
  ui["avatar-grid"].classList.toggle("avatar-grid-compact", cards.length === 3);
  updateAvatarSelection();
}

function updateAvatarSelection() {
  for (const card of ui["avatar-grid"].querySelectorAll("button")) {
    card.setAttribute("aria-pressed", String(card.dataset.avatarId === activeAvatar));
  }
}

async function showAvatar(id, file = null) {
  const choice = state.health?.avatars?.find((item) => item.id === id);
  if (!file && !choice) return;
  const change = ++avatarChange;
  const source = file ?? (id === "default" ? "/avatar-model.livliv" : "/avatar-model/" + id + ".livliv");
  const model = await avatar.load(source, choice?.attribution);
  if (change !== avatarChange) return;
  if (model) {
    activeAvatar = file ? "imported" : id;
    if (!file) selectAvatarVoice(id);
  }
  updateAvatarSelection();
  updateWelcome();
  ui["avatar-feedback"].textContent = model
    ? (file ? "Personaje importado durante esta sesión." : "")
    : "No se pudo cargar ese personaje.";
}

async function ensureSession(feedback = ui.status) {
  if (state.session) return true;
  if (state.changing) return false;
  state.changing = true;
  controls();
  try {
    if (!state.health) await health();
    if (!state.health) return false;
    state.session = await (await api("/api/sessions", {
      json: { schema_version: "1.0.0", kiosk_id: state.health.kiosk_id }
    })).json();
    setExpiry(state.session.expires_at);
    ui.reset.hidden = true;
    return true;
  } catch (error) {
    status(error.message, "error", feedback);
    ui.reset.hidden = error.code !== "session_conflict";
    return false;
  } finally {
    state.changing = false;
    controls();
  }
}

function token() {
  const { kiosk_id, session_id, generation_epoch, schema_version } = state.session;
  return { kiosk_id, session_id, generation_epoch, schema_version };
}

function holds(work) {
  return state.work === work && state.session?.session_id === work.data.session_id
    && state.session.generation_epoch === work.data.generation_epoch;
}

function begin(kind, data) {
  const work = { kind, data, abort: new AbortController(), sent: false };
  state.work = work;
  setExpiry(new Date(Date.now() + state.session.idle_timeout_seconds * 1000).toISOString());
  controls();
  return work;
}

function cancelLocal() {
  const work = state.work;
  state.work = null;
  work?.abort.abort();
  work?.dispose?.();
  if (state.session) setExpiry(new Date(Date.now() + state.session.idle_timeout_seconds * 1000).toISOString());
  assistantPhase("ready");
  controls();
  return work;
}

async function command(name, focus = ui.question) {
  if (state.changing) return;
  const work = cancelLocal();
  const stopping = name === "stop_response";
  if (!state.session || (stopping && !work)) return;
  const feedback = stopping ? playbackFeedback(work?.kind) : ui.status;
  if (stopping && !work.sent) {
    status(stoppedMessages[work.kind], "neutral", feedback, 4000);
    focus.focus();
    return;
  }
  state.changing = true;
  if (name === "new_query") clearQuery();
  if (name === "end_session") resetView();
  controls();
  try {
    if (stopping && work.audioReady) {
      await api("/api/voice/finish", { json: work.data });
    } else {
      const payload = { ...token(), command_id: crypto.randomUUID(), command: name };
      if (stopping) payload.request_id = work.data.request_id;
      const result = await (await api("/api/session-command", { json: payload })).json();
      state.session = result.state === "ended" ? null : result;
      if (stopping && state.last) {
        if (work.data.request_id === state.last.request_id) {
          state.last = null;
          ui["answer-actions"].querySelector("[data-speak]")?.remove();
        } else {
          state.last.generation_epoch = result.generation_epoch;
        }
      }
      setExpiry(state.session?.expires_at);
    }
    if (stopping) status(stoppedMessages[work.kind], "neutral", feedback, 4000);
  } catch (error) {
    if (!stopping || ["session_expired", "session_not_found", "stale_generation"].includes(error.code)) {
      resetView();
      state.session = null;
      setExpiry(null);
      ui.reset.hidden = false;
      status(error.message, "error");
    } else {
      status(error.message, "error", feedback);
    }
  } finally {
    state.changing = false;
    controls();
    focus.focus();
  }
}

function link(label, url, { document: localDocument = false } = {}) {
  let parsed;
  try { parsed = new URL(url, location.origin); } catch { return null; }
  const localPdf = localDocument && parsed.origin === location.origin
    && /^\/api\/documents\/[1-9]\d*\/original\.pdf$/.test(parsed.pathname)
    && /^#page=[1-9]\d*$/.test(parsed.hash) && !parsed.search;
  if ((!localPdf && parsed.protocol !== "https:") || parsed.username || parsed.password) return null;
  const anchor = document.createElement("a");
  anchor.textContent = label;
  anchor.href = parsed.href;
  anchor.target = "_blank";
  anchor.rel = "noopener noreferrer";
  return anchor;
}

function render(heading, text, citations = []) {
  ui.answer.hidden = false;
  ui["answer-heading"].textContent = heading;
  ui["answer-text"].textContent = text;
  ui["answer-actions"].replaceChildren();
  ui.citations.replaceChildren();
  for (const source of citations) {
    const reference = link(source.title, source.document_url || source.source_url,
                           { document: Boolean(source.document_url) });
    if (!reference) continue;
    const item = document.createElement("li");
    const metadata = document.createElement("span");
    metadata.className = "source-meta";
    const origin = source.origin === "web" ? "Fuente web · " + source.site_name
      : source.fragment_id.startsWith("fragment-web-") ? "Referencia pública" : "Documento local";
    const consulted = source.origin === "web" && !Number.isNaN(Date.parse(source.consulted_at))
      ? "Consultada: " + new Date(source.consulted_at).toLocaleString("es-MX") : null;
    metadata.textContent = [origin, source.origin === "web" ? null : source.publisher,
      sourceValidity[source.validity], source.source_location, consulted].filter(Boolean).join(" · ");
    item.append(reference, metadata);
    ui.citations.append(item);
  }
  ui.sources.hidden = !ui.citations.childElementCount;
  ui.sources.open = false;
  ui["answer-heading"].focus({ preventScroll: true });
  requestAnimationFrame(() => {
    const thread = ui.answer.closest(".chat-thread");
    if (!thread || ui.answer.hidden) return;
    const top = thread.scrollTop + ui.answer.getBoundingClientRect().top - thread.getBoundingClientRect().top - 12;
    thread.scrollTo({ top, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
  });
}

async function copyAnswer() {
  const answer = ui["answer-text"];
  const text = answer.innerText.trim();
  if (!text || ui.answer.hidden) return;
  let copied = false;
  try {
    await navigator.clipboard.writeText(text);
    copied = true;
  } catch {
    // Clipboard access can be blocked by the browser.
  }
  if (!ui.answer.hidden && answer.innerText.trim() === text) {
    status(copied ? "Copiada" : "No se pudo copiar", copied ? "success" : "error", ui["copy-status"], 2200);
  }
}

if ("CommandEvent" in window) {
  ui["answer-text"].addEventListener("command", (event) => {
    if (event.command === "--copy-answer") void copyAnswer();
  });
} else {
  ui["copy-answer"].addEventListener("click", copyAnswer);
}

async function showCampus(button) {
  if (state.work || state.changing) return;
  if (!(await ensureSession())) return;
  const snapshot = token();
  button.disabled = true;
  try {
    const data = await (await api("/api/campus")).json();
    if (state.session?.session_id !== snapshot.session_id || state.work || state.changing) return;
    archiveTurn();
    clearAnswer();
    state.last = null;
    render("Ubicación general del campus", data.address + "\n\nLa ubicación del kiosco dentro del campus está sin confirmar.",
           [data.citation]);
    const map = link("Abrir mapa externo (requiere Internet)", data.external_url);
    if (map) ui["answer-actions"].append(map);
    status("");
  } catch (error) {
    if (state.session?.session_id === snapshot.session_id) status(error.message, "error");
  } finally {
    button.disabled = false;
  }
}

async function ask(event) {
  event.preventDefault();
  const text = ui.question.value.trim();
  if (!text || state.work || state.changing) return;
  const autoSpeech = Boolean(state.health?.voices?.length);
  const preparedAudio = autoSpeech ? sound().catch(() => null) : null;
  if (!(await ensureSession())) return;
  ui.question.value = "";
  let evidencePending = false;
  state.last = null;
  archiveTurn();
  clearAnswer();
  ui["question-echo"].textContent = text;
  ui["question-bubble"].hidden = false;
  ui["question-bubble"].scrollIntoView({ block: "nearest" });
  const work = begin("query", { ...token(), request_id: crypto.randomUUID() });
  work.sent = true;
  status(state.health?.web_search_configured
    ? "Consultando información local y, si hace falta, fuentes web…" : "Preparando una respuesta…");
  assistantPhase("processing");
  const slow = setTimeout(() => {
    if (holds(work)) status("Sigo revisando la información. Puedes detener la consulta cuando quieras.");
  }, 8000);
  try {
    const response = await api("/api/query", { json: { ...work.data, text, ...(activeAvatar ? { avatar_id: activeAvatar } : {}) }, signal: work.abort.signal });
    const result = await response.json();
    if (!holds(work) || Object.keys(work.data).some((key) => result[key] !== work.data[key])) return;
    refreshExpiry(response);
    state.last = work.data;
    render(headings[result.status], result.text, result.citations);
    if (state.health?.voices?.length) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "audio-replay";
      button.setAttribute("aria-label", "Escuchar respuesta");
      button.title = "Escuchar respuesta";
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("viewBox", "0 0 24 24");
      svg.setAttribute("aria-hidden", "true");
      const path = document.createElementNS(svg.namespaceURI, "path");
      path.setAttribute("d", "M11 4 6 8H3v8h3l5 4V4Zm4 4a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14");
      svg.append(path);
      button.append(svg);
      button.dataset.speak = "";
      button.addEventListener("click", () => speak());
      ui["answer-actions"].append(button);
    }
    if (result.actions.some((action) => action.type === "display_location" && action.target_id === "upv-campus-victoria")) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = "Ver ubicación general";
      button.addEventListener("click", () => showCampus(button));
      ui["answer-actions"].append(button);
    }
    status("");
  } catch (error) {
    if (holds(work)) {
      evidencePending = error.code === "evidence_unavailable";
      status(error.message, "error");
      if (["session_expired", "session_not_found", "stale_generation"].includes(error.code)) {
        state.session = null;
        resetView();
        setExpiry(null);
      }
    }
  } finally {
    clearTimeout(slow);
    if (state.work === work) cancelLocal();
  }
  if (autoSpeech && state.last === work.data) void speak({ preparedAudio });
  if (autoSpeech && evidencePending) {
    void speak({ intro: true, preparedAudio, after: "Las fuentes de esta consulta aún no están disponibles." });
  }
}

async function sound() {
  audioContext ??= new AudioContext();
  return audioContext.resume().then(() => audioContext);
}

async function speak({ intro = false, sample = false, preparedAudio = null, after = "" } = {}) {
  const announcement = intro || sample;
  if (state.work || state.changing || (!announcement && !state.last)) return;
  const kind = sample ? "sample" : intro ? "intro" : "speech";
  const feedback = playbackFeedback(kind);
  const audio = preparedAudio ?? sound().catch(() => null);
  if (announcement && !(await ensureSession(feedback))) return;
  const data = announcement ? { ...token(), request_id: crypto.randomUUID() } : state.last;
  const work = begin(kind, data);
  const voiceId = selectedVoice;
  status("Preparando audio…", "info", feedback);
  assistantPhase("preparing");
  try {
    const context = await audio;
    if (!holds(work)) return;
    if (!context) throw new Error("Audio no disponible.");
    work.sent = true;
    const route = sample ? "sample" : intro ? "intro" : "speak";
    const response = await api("/api/voice/" + route, {
      json: { ...work.data, voice_id: voiceId, ...(activeAvatar ? { avatar_id: activeAvatar } : {}) }, signal: work.abort.signal
    });
    work.audioReady = true;
    const leaseMs = Number(response.headers.get("X-Kiosk-Speech-Remaining-Ms"));
    const endAt = leaseMs < 0 ? Infinity : performance.now() + leaseMs - 200;
    const buffer = await context.decodeAudioData(await response.arrayBuffer());
    if (!holds(work)) return;
    refreshExpiry(response);
    const remaining = (endAt - performance.now()) / 1000;
    if (remaining <= 0) throw new Error("Plazo de audio agotado.");
    const source = context.createBufferSource();
    const analyser = context.createAnalyser();
    analyser.fftSize = 256;
    source.buffer = buffer;
    const gain = context.createGain();
    work.gain = gain;
    gain.gain.value = .9;
    source.connect(analyser).connect(gain).connect(context.destination);
    const wave = new Float32Array(analyser.fftSize);
    let frame;
    assistantPhase("speaking");
    function measure() {
      if (!holds(work)) return;
      analyser.getFloatTimeDomainData(wave);
      avatar.level(Math.sqrt(wave.reduce((sum, item) => sum + item ** 2, 0) / wave.length) * 5);
      frame = requestAnimationFrame(measure);
    }
    status(sample ? "Reproduciendo muestra…" : intro ? "Reproduciendo presentación…" : "Leyendo respuesta…",
           "info", feedback);
    await new Promise((resolve) => {
      work.dispose = () => {
        cancelAnimationFrame(frame);
        source.disconnect();
        analyser.disconnect();
        gain.disconnect();
        try { source.stop(); } catch { /* Already stopped. */ }
        resolve();
      };
      source.onended = resolve;
      source.start(0, 0, Math.min(remaining, buffer.duration));
      measure();
    });
    if (holds(work)) {
      assistantPhase("ready");
      status(remaining < buffer.duration ? "El audio alcanzó su límite de tiempo." : after, "info", feedback);
    }
  } catch {
    if (holds(work)) status(announcement ? "No se pudo reproducir el audio. Intenta de nuevo."
      : "No se pudo reproducir el audio. La respuesta está disponible en texto.", "error", feedback);
  } finally {
    if (holds(work) && work.audioReady) {
      await api("/api/voice/finish", { json: work.data, signal: work.abort.signal })
        .catch(() => { if (holds(work)) status("La voz estará disponible tras liberar la consulta.", "warning", feedback); });
    }
    if (state.work === work) cancelLocal();
  }
}

ui["query-form"].addEventListener("submit", ask);
ui.send.addEventListener("click", (event) => {
  if (state.work) {
    event.preventDefault();
    void command("stop_response", ui.send);
  }
});
ui.new.addEventListener("click", () => command("new_query"));
ui.end.addEventListener("click", () => command("end_session"));
ui.retry.addEventListener("click", () => health({ retryAvatar: true }));
ui.personalize.addEventListener("click", () => ui["character-dialog"].showModal());
ui["close-characters"].addEventListener("click", () => ui["character-dialog"].close());
ui["assistant-phase"].addEventListener("dblclick", () => {
  if (ui["assistant-phase"].dataset.phase !== "ready" || state.work || state.changing) return;
  avatarCatalogUnlocked = true;
  renderAvatarCatalog(state.health?.avatars || []);
  controls();
});
ui["avatar-grid"].addEventListener("click", async (event) => {
  const card = event.target.closest("button[data-avatar-id]");
  if (!card || state.work || state.changing) return;
  const id = card.dataset.avatarId;
  if (id === activeAvatar) return;
  // Resume audio during the user gesture, before the asynchronous model load.
  const preparedAudio = sound().catch(() => null);
  // new_query clears both the visible turns and the backend's conversational
  // context, and advances the epoch so previous results cannot enter this view.
  if (state.session) await command("new_query", ui.personalize);
  if (!(await ensureSession())) return;
  const session = token();
  state.changing = true;
  controls();
  try {
    await showAvatar(id);
    if (activeAvatar !== id || !state.session || state.work
        || Object.keys(session).some((key) => state.session[key] !== session[key])) return;
    clearQuery();
    const introduction = introductionText();
    render("Presentación", introduction);
    ui["character-dialog"].close();
  } finally {
    state.changing = false;
    controls();
  }
  if (activeAvatar === id && state.session && state.health.voices?.length) {
    void speak({ intro: true, preparedAudio });
  }
});
ui.extend.addEventListener("click", async () => {
  if (!state.session) return;
  const id = state.session.session_id;
  try {
    const response = await api("/api/session-activity", { json: token() });
    if (state.session?.session_id === id) refreshExpiry(response);
  } catch (error) {
    if (state.session?.session_id === id) status(error.message, "error");
  }
});
ui.reset.addEventListener("click", async () => {
  cancelLocal();
  resetView();
  setExpiry(null);
  state.session = null;
  try {
    await api("/api/reset", { post: true });
    ui.reset.hidden = true;
    status("");
    ui.question.focus();
  } catch (error) {
    status(error.message, "error");
  }
  controls();
});
for (const button of document.querySelectorAll("[data-question]")) {
  button.addEventListener("click", () => {
    if (state.work || state.changing) return;
    ui.question.value = button.dataset.question;
    ui["query-form"].requestSubmit();
  });
}
window.addEventListener("pagehide", () => {
  cancelLocal();
  resetView({ restoreAvatar: false });
  avatarChange += 1;
  avatar.dispose();
  state.session = null;
  setExpiry(null);
});
void health();
