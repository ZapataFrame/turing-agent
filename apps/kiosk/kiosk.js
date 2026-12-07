import { Avatar } from "/avatar.js";
import { responseCard } from "/response-card.js";
import { safeLink } from "/response-text.js";
import { icon } from "/icons.js";
import { createVoiceInput, voiceCaptureSupport } from "/voice-input.js";
import { bindVoiceInputControls } from "/voice-input-controls.js";
import { IdleSession } from "/idle-session.js";

const byId = (id) => document.getElementById(id);
const ui = Object.fromEntries(
  ["playback-announcement", "query-phase-announcement", "idle-countdown", "idle-progress", "idle-progress-fill", "idle-announcement", "idle-error", "external-dialog", "external-domain", "external-skip", "external-open", "external-cancel", "history-limit", "voice-mute", "voice-tooltip", "voice-status", "question-count", "session-tools", "new", "end", "campus", "answer",
   "query-form", "question", "question-lock", "send", "microphone", "capture-status",
   "status", "retry", "reset", "idle", "avatar", "credit",
   "personalize", "character-dialog", "close-characters",
   "avatar-grid", "avatar-feedback", "intro-status", "assistant-jump",
   "assistant-phase", "question-bubble", "question-echo", "conversation-history", "welcome-introduction"]
    .map((id) => [id, byId(id)])
);
ui["question-lock"].append(icon("lock"));
ui.personalize.append(icon("characters"));
ui.microphone.append(icon("microphone"));
const avatar = new Avatar(ui.avatar, ui.credit);
const state = { health: null, session: null, work: null, changing: false, last: null, current: null, turns: [], turnNumber: 0, muted: false };
let voiceInput;
let captureRequested = false;
const captureContexts = new Map();
const sessionKey = "upv-kiosk-session";
let pendingSession = null;
try { pendingSession = JSON.parse(sessionStorage.getItem(sessionKey)); } catch { /* Storage can be unavailable. */ }

function rememberSession() {
  try {
    if (state.session) sessionStorage.setItem(sessionKey, JSON.stringify(token()));
    else if (!pendingSession) sessionStorage.removeItem(sessionKey);
  } catch { /* The kiosk remains usable without browser storage. */ }
}
const headings = {
  answered: "Respuesta", no_evidence: "Información insuficiente",
  needs_clarification: "Orientación", conflict: "Fuentes por contrastar"
};
const assistantPhases = {
  ready: "Listo", processing: "Consultando", preparing: "Preparando voz", speaking: "Hablando"
};
const stoppedMessages = {
  query: "Consulta detenida.", speech: "Lectura detenida.",
  intro: "Presentación detenida."
};
const feedbackTimers = new Map();
let playbackAnnouncementOwner;
let audioContext;
let activeAvatar, avatarChange = 0, selectedVoice = "default";

function initialAvatar() {
  return (state.health?.avatars || [])[0];
}

function status(text, tone = "info", feedback = ui.status, duration = 0) {
  clearTimeout(feedbackTimers.get(feedback));
  feedbackTimers.delete(feedback);
  if (feedback.classList.contains("reading-status")) {
    const routine = !["error", "warning"].includes(tone);
    if (routine && text) {
      playbackAnnouncementOwner = feedback;
      ui["playback-announcement"].textContent = text;
    } else if (playbackAnnouncementOwner === feedback) {
      ui["playback-announcement"].textContent = "";
    }
    if (routine) text = "";
  }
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

async function api(path, { json, signal, post = false } = {}) {
  const response = await fetch(path, {
    method: post || json ? "POST" : "GET", signal: signal ?? AbortSignal.timeout(8000),
    headers: json ? { "Content-Type": "application/json" } : undefined,
    body: json ? JSON.stringify(json) : undefined,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw Object.assign(new Error(error.message || "El servicio local no respondió. Inténtalo de nuevo."), error);
  }
  return response;
}

function updateSend() {
  const active = state.work?.kind === "query";
  const hasText = Boolean(ui.question.value.trim());
  ui.send.disabled = state.changing || Boolean(state.work && !active) || (!active && !hasText);
  ui.send.type = active ? "button" : "submit";
  ui.send.setAttribute("aria-label", active ? "Detener" : "Enviar consulta");
  ui.send.title = active ? "Detener" : "Enviar consulta";
  ui.send.dataset.action = active ? "stop" : "query";
  ui.send.dataset.ready = String(hasText && !state.work && !state.changing);
  const symbol = active ? "stop" : "send";
  if (ui.send.dataset.symbol !== symbol) {
    ui.send.replaceChildren(icon(symbol));
    ui.send.dataset.symbol = symbol;
  }
}

function isPlaybackWork(work) {
  return Boolean(work && (work.kind === "speech" || work.kind === "intro"));
}

function clearCaptureStatus() {
  ui["capture-status"].textContent = "";
  ui["capture-status"].dataset.tone = "info";
  ui["capture-status"].classList.add("visually-hidden");
}

function controls() {
  rememberSession();
  const active = Boolean(state.work);
  const locked = active || state.changing;
  const capturing = state.work?.kind === "capture";
  const captureSupport = voiceCaptureSupport();
  ui.microphone.disabled = !state.health?.stt_ready || !captureSupport.ready || (state.changing && !captureRequested) || (capturing && ui.microphone.dataset.capturePhase === "transcribing") || (active && !capturing && state.work.kind === "query");
  ui.microphone.setAttribute("aria-pressed", String(Boolean(capturing)));
  const recording = capturing && ui.microphone.dataset.capturePhase === "recording";
  ui.microphone.dataset.recording = String(Boolean(recording));
  const microphoneIcon = recording ? "recording" : "microphone";
  if (ui.microphone.dataset.symbol !== microphoneIcon) {
    ui.microphone.replaceChildren(icon(microphoneIcon));
    ui.microphone.dataset.symbol = microphoneIcon;
  }
  const microphoneLabel = !state.health?.stt_ready ? "Reconocimiento local no disponible"
    : !captureSupport.ready ? "Micrófono no compatible en este navegador"
    : recording ? "Terminar grabación" : ui.microphone.dataset.capturePhase === "preparing" ? "Cancelar preparación"
    : ui.microphone.dataset.capturePhase === "transcribing" ? "Transcribiendo…" : "Empezar a hablar";
  ui.microphone.setAttribute("aria-label", microphoneLabel);
  byId("microphone-hint")?.replaceChildren(document.createTextNode(microphoneLabel));
  ui["session-tools"].hidden = !state.session;
  ui.new.disabled = ui.end.disabled = state.changing;
  updateSend();
  ui.question.readOnly = locked;
  ui.question.parentElement.dataset.locked = String(locked);
  ui["question-lock"].hidden = !locked;
  ui.question.placeholder = !locked ? "Escribe aquí tu pregunta…"
    : state.work?.kind === "query" ? "Consulta en curso"
    : state.work?.kind === "capture" ? (ui.microphone.dataset.capturePhase === "transcribing" ? "Transcribiendo…" : "Grabación en curso")
    : state.work ? "Lectura en curso" : "Un momento…";
  ui["query-form"].setAttribute("aria-busy", String(locked));
  for (const button of document.querySelectorAll("[data-question]")) button.disabled = locked;
  const hasAvatars = Boolean(state.health?.avatar_ready);
  ui["assistant-jump"].hidden = ui.personalize.hidden = !hasAvatars;
  ui.personalize.disabled = locked;
  for (const card of ui["avatar-grid"].querySelectorAll("button")) card.disabled = locked;
  const cards = state.current && !state.turns.includes(state.current) ? [...state.turns, state.current] : state.turns;
  for (const turn of cards) {
    if (!turn.view) continue;
    const replay = turn.view.replay;
    if (!replay) continue;
    const reading = isPlaybackWork(state.work)
      && (state.work.turn === turn || (state.work.kind === "intro" && turn === state.current));
    replay.disabled = state.changing || (!reading && (locked || state.muted || !state.health?.voices?.length));
    const symbol = reading ? "stop" : "volume";
    if (replay.dataset.symbol !== symbol) {
      replay.replaceChildren(icon(symbol));
      replay.dataset.symbol = symbol;
    }
    const label = reading ? "Detener" : turn.announcement ? "Escuchar presentación" : `Escuchar respuesta ${turn.number || "actual"}`;
    replay.setAttribute("aria-label", label);
    replay.title = label;
    replay.dataset.playing = String(Boolean(reading));
  }
  ui["voice-mute"].disabled = !state.health?.voices?.length;
  const mute = ui["voice-mute"];
  mute.setAttribute("aria-pressed", String(state.muted));
  const symbol = !state.health?.voices?.length || state.muted ? "muted" : "volume";
  if (mute.dataset.symbol !== symbol) {
    mute.replaceChildren(icon(symbol));
    mute.dataset.symbol = symbol;
  }
  const voiceHint = !state.health?.voices?.length ? "La voz no está disponible" : state.muted ? "Activar voz" : "Silenciar voz";
  mute.parentElement.dataset.voiceHint = voiceHint;
  ui["voice-tooltip"].textContent = voiceHint;
  ui["voice-status"].textContent = !state.health?.voices?.length
    ? "La voz no está disponible. Puedes continuar por texto."
    : state.muted ? "Voz silenciada" : "";
}

function card(root, turn, current = false) {
  turn.view = responseCard(root, turn, { current, link, status,
    speak: (item) => {
      const reading = isPlaybackWork(state.work)
        && (state.work.turn === item || (state.work.kind === "intro" && item === state.current));
      if (reading) return command("stop_response", item.view.replay);
      return speak({ turn: item, intro: Boolean(item.announcement) });
    } });
  return turn.view;
}

function archiveTurn() {
  const turn = state.current;
  if (!turn?.request_id) return;
  const wrapper = document.createElement("div");
  wrapper.className = "history-turn";
  const question = document.createElement("div");
  question.className = "question-bubble";
  const label = document.createElement("span");
  label.textContent = "Tú";
  const text = document.createElement("p");
  text.textContent = turn.question;
  question.append(label, text);
  const answer = document.createElement("section");
  card(answer, turn);
  wrapper.append(question, answer);
  ui["conversation-history"].append(wrapper);
}

function clearAnswer() {
  ui["question-bubble"].hidden = true;
  ui["question-echo"].textContent = "";
  ui.answer.hidden = true;
  state.current = null;
  ui.answer.replaceChildren();
  ui["query-phase-announcement"].textContent = "";
  ui.answer.setAttribute("aria-busy", "false");
  delete ui.answer.dataset.pendingRequest;
}

function clearQuery() {
  clearCaptureStatus();
  playbackAnnouncementOwner = null;
  ui["playback-announcement"].textContent = "";
  state.last = null;
  state.turns = [];
  state.turnNumber = 0;
  status("", "info", ui["history-limit"]);
  for (const timer of feedbackTimers.values()) clearTimeout(timer);
  feedbackTimers.clear();
  ui["conversation-history"].replaceChildren();
  clearAnswer();
  ui.question.value = "";
  composerSize();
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
  state.muted = false;
  skipExternalConfirm = false;
  renderAvatarCatalog(state.health?.avatars || []);
  selectedVoice = "default";
  ui["character-dialog"].close();
  ui["character-dialog"].removeAttribute("data-closing");
  ui["external-dialog"].close();
  ui["external-dialog"].removeAttribute("data-closing");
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

const idleSession = new IdleSession({
  dialog: ui.idle, announcement: ui["idle-announcement"], countdown: ui["idle-countdown"],
  progress: ui["idle-progress"], fill: ui["idle-progress-fill"], error: ui["idle-error"],
  getSession: () => state.session,
  protectedWork: () => state.changing || Boolean(state.work && state.health?.request_timeout_seconds === 0),
  renew: async (snapshot, signal) => {
    const response = await api("/api/session-activity", {json:snapshot, signal});
    return response.headers.get("X-Kiosk-Expires-At");
  },
  expire: (sessionId) => {
    if (state.session?.session_id !== sessionId) return;
    const data = {...token(), command_id:crypto.randomUUID(), command:"end_session"};
    state.session = null;
    cancelLocal();
    resetView();
    idleSession.clear(true);
    controls();
    status("La sesión terminó por inactividad. Puedes iniciar otra consulta.", "warning");
    // Also close a server session still alive due to timer or clock differences.
    void api("/api/session-command", {json:data}).catch(() => {});
  }
});
function setExpiry(value) { idleSession.setExpiry(value); }

function refreshExpiry(response) {
  const expiry = response.headers.get("X-Kiosk-Expires-At");
  if (expiry && state.session) {
    if (Date.parse(expiry)>Date.parse(state.session.expires_at)) state.session.expires_at = expiry;
    setExpiry(state.session.expires_at);
  }
}

async function health({ retryAvatar = false } = {}) {
  try {
    state.health = await (await api("/api/health")).json();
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
  const cards = choices.map(({ id, name, thumbnail }) => {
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

async function showAvatar(id) {
  const choice = state.health?.avatars?.find((item) => item.id === id);
  if (!choice) return;
  const change = ++avatarChange;
  const source = id === "default" ? "/avatar-model.livliv" : "/avatar-model/" + id + ".livliv";
  const model = await avatar.load(source, choice.attribution);
  if (change !== avatarChange) return;
  if (model) {
    activeAvatar = id;
    selectAvatarVoice(id);
  }
  updateAvatarSelection();
  updateWelcome();
  ui["avatar-feedback"].textContent = model ? "" : "No se pudo cargar ese personaje.";
}

async function ensureSession(feedback = ui.status) {
  if (state.session) return true;
  if (state.changing) return false;
  state.changing = true;
  controls();
  try {
    if (!state.health) await health();
    if (!state.health) return false;
    if (pendingSession) {
      try {
        // Replace only this tab's previous session, clearing context and cancelling old work.
        const { schema_version, kiosk_id, session_id, generation_epoch } = pendingSession;
        state.session = await (await api("/api/session-command", {
          json: { schema_version, kiosk_id, session_id, generation_epoch,
                  command: "new_query", command_id: crypto.randomUUID() }
        })).json();
        pendingSession = null;
      } catch (error) {
        if (!["session_expired", "session_not_found", "stale_generation", "invalid_request", "unsupported_schema_version"].includes(error.code)) throw error;
        pendingSession = null;
      }
    }
    if (!state.session) {
      state.session = await (await api("/api/sessions", {
        json: { schema_version: "1.0.0", kiosk_id: state.health.kiosk_id }
      })).json();
    }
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
  setExpiry(state.session.expires_at);
  controls();
  return work;
}

function cancelLocal() {
  const work = state.work;
  state.work = null;
  if (work?.kind === "capture") voiceInput?.cancel(false);
  clearTimeout(work?.progressTimer);
  work?.abort.abort();
  work?.dispose?.();
  if (state.session) setExpiry(state.session.expires_at);
  assistantPhase("ready");
  controls();
  return work;
}

async function command(name, focus = ui.question) {
  if (state.changing) return;
  const work = cancelLocal();
  const stopping = name === "stop_response";
  if (!state.session || (stopping && !work)) return;
  const feedback = stopping ? work?.turn?.view?.speech || playbackFeedback(work?.kind) : ui.status;
  if (stopping && !work.sent) {
    if (work.kind === "query") finishPending("Consulta detenida. Puedes escribir otra pregunta.");
    status(stoppedMessages[work.kind], "neutral", feedback, 4000);
    focus.focus();
    return;
  }
  state.changing = true;
  if (name === "new_query") clearQuery();
  if (name === "end_session") resetView();
  controls();
  try {
    if (stopping && work.kind !== "query") {
      const response = await api("/api/voice/finish", { json: work.data });
      refreshExpiry(response);
    } else {
      const payload = { ...token(), command_id: crypto.randomUUID(), command: name };
      if (stopping) payload.request_id = work.data.request_id;
      const result = await (await api("/api/session-command", { json: payload })).json();
      if (name === "new_query" || name === "end_session") skipExternalConfirm = false;
      state.session = result.state === "ended" ? null : result;
      setExpiry(state.session?.expires_at);
    }
    if (stopping) {
      if (work.kind === "query") finishPending("Consulta detenida. Puedes escribir otra pregunta.");
      status(stoppedMessages[work.kind], "neutral", feedback, 4000);
    }
  } catch (error) {
    if (!stopping || ["session_expired", "session_not_found", "stale_generation"].includes(error.code)) {
      resetView();
      state.session = null;
      setExpiry(null);
      ui.reset.hidden = false;
      status(error.message, "error");
    } else {
      if (work?.kind === "query") finishPending("No se pudo confirmar la detención. Usa Nueva consulta para continuar.", "error");
      status(error.message, "error", feedback);
    }
  } finally {
    state.changing = false;
    controls();
    focus.focus();
  }
}

let supportsDisplayTransition;
function canTransitionDisplay() {
  if (supportsDisplayTransition !== undefined) return supportsDisplayTransition;
  if (!window.CSS?.supports?.("transition-behavior", "allow-discrete") || !document.body) return false;
  const probe = document.createElement("div");
  probe.style.cssText = "transition: display 1s allow-discrete !important; display: block;";
  document.body.appendChild(probe);
  getComputedStyle(probe).display;
  probe.style.display = "none";
  supportsDisplayTransition = getComputedStyle(probe).display === "block";
  probe.remove();
  return supportsDisplayTransition;
}
function supportsTopLayerExit() {
  return Boolean(window.CSS?.supports?.("overlay", "auto") && canTransitionDisplay());
}
function openDialog(dialog) {
  dialog.removeAttribute("data-closing");
  if (!dialog.open) dialog.showModal();
}
async function closeDialog(dialog) {
  if (!dialog.open || dialog.hasAttribute("data-closing")) return;
  if (!supportsTopLayerExit()) {
    dialog.setAttribute("data-closing", "");
    const animations = dialog.getAnimations({ subtree: true });
    if (animations.length > 0) {
      await Promise.race([
        Promise.allSettled(animations.map((animation) => animation.finished)),
        new Promise((resolve) => setTimeout(resolve, 300)),
      ]);
    }
    if (!dialog.hasAttribute("data-closing")) return;
    // Close BEFORE removing data-closing so the dialog never flashes a frame at opacity 1.
    dialog.close();
    dialog.removeAttribute("data-closing");
    return;
  }
  dialog.close();
}

let externalOrigin = null;
let skipExternalConfirm = false;
function link(label, url, options) {
  const anchor = safeLink(label, url, options);
  if (anchor?.hasAttribute("data-external")) {
    anchor.addEventListener("click", (event) => {
      if (skipExternalConfirm) {
        if (isPlaybackWork(state.work)) void command("stop_response", anchor);
        return;
      }
      event.preventDefault();
      externalOrigin = anchor;
      ui["external-domain"].textContent = new URL(anchor.href).hostname;
      ui["external-skip"].checked = false;
      ui["external-open"].href = anchor.href;
      openDialog(ui["external-dialog"]);
    });
  }
  return anchor;
}
ui["external-dialog"].addEventListener("close", () => {
  if (externalOrigin?.isConnected) externalOrigin.focus({ preventScroll: true });
  externalOrigin = null;
  ui["external-skip"].checked = false;
  ui["external-open"].removeAttribute("href");
});
ui["external-cancel"].addEventListener("click", () => void closeDialog(ui["external-dialog"]));
ui["external-open"].addEventListener("click", () => {
  if (ui["external-skip"].checked) skipExternalConfirm = true;
  if (isPlaybackWork(state.work)) void command("stop_response", externalOrigin);
  void closeDialog(ui["external-dialog"]);
});
for (const dialog of [ui["character-dialog"], ui["external-dialog"]]) {
  dialog.addEventListener("cancel", (event) => {
    if (supportsTopLayerExit()) return;
    event.preventDefault();
    void closeDialog(dialog);
  });
}
if (!("closedBy" in HTMLDialogElement.prototype)) {
  const outside = (event, dialog) => {
    const rect = dialog.getBoundingClientRect();
    return event.clientX < rect.left || event.clientX > rect.right
      || event.clientY < rect.top || event.clientY > rect.bottom;
  };
  for (const dialog of document.querySelectorAll('dialog[closedby="any"]')) {
    let pressedOutside = false;
    dialog.addEventListener("pointerdown", (event) => { pressedOutside = outside(event, dialog); });
    dialog.addEventListener("pointerup", (event) => { if (pressedOutside && outside(event, dialog)) void closeDialog(dialog); });
  }
}

function render(heading, text, citations = [], turn = null) {
  ui["query-phase-announcement"].textContent = "";
  turn ??= { heading, text, citations, number: null };
  state.current = turn;
  ui.answer.hidden = false;
  const view = card(ui.answer, turn, true);
  // The current response may receive focus; actions on older cards never do.
  view.heading.focus({ preventScroll: true });
  requestAnimationFrame(() => {
    if (state.current !== turn) return;
    const thread = ui.answer.closest(".chat-thread");
    const top = thread.scrollTop + ui.answer.getBoundingClientRect().top - thread.getBoundingClientRect().top - 12;
    thread.scrollTo({ top, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
  });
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
    if (map) state.current.view.extraActions.append(map);
    status("");
  } catch (error) {
    if (state.session?.session_id === snapshot.session_id) status(error.message, "error");
  } finally {
    button.disabled = false;
  }
}

function showPending(work) {
  ui.answer.hidden = false;
  ui.answer.className = "answer pending-answer";
  ui.answer.dataset.pendingRequest = work.data.request_id;
  ui.answer.setAttribute("aria-busy", "true");
  ui.answer.setAttribute("aria-labelledby", "answer-heading");
  const heading = document.createElement("h2");
  heading.id = "answer-heading";
  heading.textContent = state.health?.avatars?.find(item => item.id === activeAvatar)?.name || "Asistente";
  const message = document.createElement("p");
  message.className = "pending-copy";
  message.setAttribute("role", "status");
  message.textContent = "Estoy revisando tu consulta…";
  ui["query-phase-announcement"].textContent = message.textContent;
  const typing = document.createElement("span");
  typing.className = "typing-indicator";
  typing.setAttribute("aria-hidden", "true");
  const track = document.createElement("span");
  track.className = "typing-indicator__track";
  const sprite = document.createElement("span");
  sprite.className = "typing-indicator__sprite";
  track.append(sprite);
  typing.append(track);
  ui.answer.replaceChildren(heading, message, typing);
  requestAnimationFrame(() => {
    if (!holds(work)) return;
    const thread = ui.answer.closest(".chat-thread");
    thread.scrollTo({top: thread.scrollHeight, behavior: "instant"});
  });
}

function finishPending(message, tone = "neutral") {
  if (!ui.answer.hasAttribute("data-pending-request")) return;
  delete ui.answer.dataset.pendingRequest;
  ui.answer.setAttribute("aria-busy", "false");
  ui.answer.classList.remove("pending-answer");
  ui.answer.querySelector(".typing-indicator")?.remove();
  ui["query-phase-announcement"].textContent = "";
  const feedback = ui.answer.querySelector(".pending-copy");
  feedback.textContent = message;
  feedback.dataset.tone = tone;
}

const phaseMessages = {
  reviewing_query: "Estoy revisando tu consulta…",
  local_search: "Estoy consultando los documentos disponibles…",
  web_search: "No encontré información suficiente en los documentos. Estoy buscando información en Internet…",
  reading_sources: "Estoy revisando la información de las fuentes encontradas…",
  composing: "Estoy preparando la respuesta…",
  completed: "Estoy terminando la consulta…"
};
function watchQueryProgress(work) {
  async function poll() {
    if (!holds(work)) return;
    try {
      const response = await api("/api/query-status", {json:work.data, signal:work.abort.signal});
      const result = await response.json();
      if (holds(work) && Object.keys(work.data).every(key => result[key] === work.data[key])
          && phaseMessages[result.phase] && ui.answer.dataset.pendingRequest === work.data.request_id) {
        const message = ui.answer.querySelector(".pending-copy");
        if (message.textContent !== phaseMessages[result.phase]) {
          message.textContent = phaseMessages[result.phase];
          ui["query-phase-announcement"].textContent = message.textContent;
        }
      }
    } catch { /* Keep the neutral preview if progress cannot be confirmed. */ }
    if (holds(work)) work.progressTimer = setTimeout(poll,750);
  }
  work.progressTimer = setTimeout(poll,250);
}

async function ask(event) {
  event.preventDefault();
  const text = ui.question.value.trim();
  if (!text || state.work || state.changing) return;
  const autoSpeech = Boolean(state.health?.voices?.length) && !state.muted;
  const preparedAudio = autoSpeech ? sound().catch(() => null) : null;
  if (!(await ensureSession())) return;
  ui.question.value = "";
  clearCaptureStatus();
  composerSize();
  state.last = null;
  archiveTurn();
  clearAnswer();
  ui["question-echo"].textContent = text;
  ui["question-bubble"].hidden = false;
  ui["question-bubble"].scrollIntoView({ block: "nearest" });
  const work = begin("query", { ...token(), request_id: crypto.randomUUID() });
  work.sent = true;
  status("");
  showPending(work);
  assistantPhase("processing");
  watchQueryProgress(work);
  try {
    const response = await api("/api/query", { json: { ...work.data, text, ...(activeAvatar ? { avatar_id: activeAvatar } : {}) }, signal: work.abort.signal });
    const result = await response.json();
    if (!holds(work) || Object.keys(work.data).some((key) => result[key] !== work.data[key])) return;
    refreshExpiry(response);
    const responseKind = response.headers.get("X-Kiosk-Response-Kind") || "standard";
    const turn = { ...result, response_kind: responseKind, question: text,
      heading: responseKind === "safety" ? "Apoyo y seguridad" : responseKind === "out_of_scope" ? "Sobre qué puedo orientarte" : headings[result.status],
      number: ++state.turnNumber, avatar_id: activeAvatar || "default", voice_id: selectedVoice };
    state.last = turn;
    state.turns.push(turn);
    if (state.turns.length > 32) {
      const retired = state.turns.shift();
      retired.view.root.closest(".history-turn")?.remove();
      status("Se conservan las últimas 32 respuestas de esta sesión.", "info", ui["history-limit"]);
    }
    render(turn.heading, turn.text, turn.citations, turn);
    if (result.actions.some((action) => action.type === "display_location" && action.target_id === "upv-campus-victoria")) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = "Ver ubicación general";
      button.addEventListener("click", () => showCampus(button));
      state.current.view.extraActions.append(button);
    }
    status("");
  } catch (error) {
    if (holds(work)) {
      finishPending(error.message, "error");
      if (["session_expired", "session_not_found", "stale_generation"].includes(error.code)) {
        state.session = null;
        resetView();
        setExpiry(null);
        status(error.message, "error");
      }
    }
  } finally {
    clearTimeout(work.progressTimer);
    if (state.work === work) cancelLocal();
  }
  if (autoSpeech && state.last?.request_id === work.data.request_id && !state.muted) void speak({ preparedAudio, turn: state.last });
}

async function sound() {
  audioContext ??= new AudioContext();
  return audioContext.resume().then(() => audioContext);
}

async function playPart(work, context, buffer, remaining) {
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
      if (remaining < buffer.duration) throw new Error("El audio alcanzó su límite de tiempo.");
      source.start();
      measure();
    });
    work.dispose?.();
    work.dispose = null;
    if (holds(work) && remaining < buffer.duration) throw new Error("El audio alcanzó su límite de tiempo.");
}

async function speak({ intro = false, preparedAudio = null, turn = state.last } = {}) {
  if (state.work || state.changing || state.muted || (!intro && !state.turns.includes(turn))) return;
  const kind = intro ? "intro" : "speech";
  const feedback = turn?.view?.speech || playbackFeedback(kind);
  const audio = preparedAudio ?? sound().catch(() => null);
  if (intro && !(await ensureSession(feedback))) return;
  if (!state.session || state.muted) return;
  const data = { ...token(), request_id: crypto.randomUUID() };
  const work = begin(kind, data);
  work.turn = intro ? null : turn;
  controls();
  const voiceId = intro ? selectedVoice : turn.voice_id;
  const avatarId = intro ? activeAvatar || "default" : turn.avatar_id;
  let failed = false;
  try {
    const context = await audio;
    if (!holds(work) || state.muted) return;
    if (!context) throw new Error("Audio no disponible.");
    let segments = 1;
    for (let index = 0; index < segments; index += 1) {
      if (!holds(work) || state.muted) break;
      work.data = { ...token(), request_id: crypto.randomUUID(),
        ...(!intro ? { response_request_id: turn.request_id, segment_index: index } : {}) };
      work.sent = true;
      work.audioReady = false;
      status(intro ? "Preparando presentación…" : `Preparando lectura de la respuesta ${turn.number}…`, "info", feedback);
      assistantPhase("preparing");
      const response = await api("/api/voice/" + (intro ? "intro" : "speak"), {
        json: { ...work.data, voice_id: voiceId, avatar_id: avatarId }, signal: work.abort.signal
      });
      work.audioReady = true;
      segments = Number(response.headers.get("X-Kiosk-Speech-Segments") || 1);
      if (!Number.isInteger(segments) || segments < 1 || segments > 32) throw new Error("Audio no disponible.");
      const leaseMs = Number(response.headers.get("X-Kiosk-Speech-Remaining-Ms"));
      const endAt = performance.now() + leaseMs - 200;
      const buffer = await context.decodeAudioData(await response.arrayBuffer());
      if (!holds(work) || state.muted) break;
      refreshExpiry(response);
      const remaining = (endAt - performance.now()) / 1000;
      if (remaining <= 0) throw new Error("Plazo de audio agotado.");
      status(intro ? "Reproduciendo presentación…" : `Leyendo respuesta ${turn.number}…`, "info", feedback);
      await playPart(work, context, buffer, remaining);
      if (!holds(work) || state.muted) break;
      const finished = await api("/api/voice/finish", { json: work.data, signal: work.abort.signal });
      refreshExpiry(finished);
      work.sent = false;
    }
    if (holds(work)) status("", "info", feedback);
  } catch (error) {
    failed = true;
    if (holds(work)) {
      if (["session_expired", "session_not_found", "stale_generation"].includes(error.code)) {
        state.session = null;
        resetView();
        setExpiry(null);
      } else status(error.code === "evidence_unavailable" || error.code === "request_conflict" ? error.message
        : "No se pudo reproducir el audio. La respuesta está disponible en texto.", "error", feedback);
    }
  } finally {
    work.dispose?.();
    if (holds(work) && work.sent) {
      try {
        const response = await api("/api/voice/finish", { json: work.data });
        if (holds(work)) refreshExpiry(response);
      } catch {
        if (holds(work) && !failed) status("La voz estará disponible tras liberar la lectura.", "warning", feedback);
      }
    }
    if (state.work === work) cancelLocal();
  }
}

let lastStageTooltipAt = 0;
function wireStageTooltip(button) {
  const host = button.parentElement;
  const dismiss = () => {
    if (!host.dataset.hintDismissed) lastStageTooltipAt = performance.now();
    host.dataset.hintDismissed = "true";
    delete host.dataset.instant;
  };
  const leave = () => {
    lastStageTooltipAt = performance.now();
    delete host.dataset.instant;
    if (document.activeElement === button) host.dataset.hintDismissed = "true";
  };
  const allow = (event) => {
    if (event?.type === "pointerenter" && event.pointerType === "touch") return;
    const recent = performance.now() - lastStageTooltipAt < 350;
    if (recent) host.dataset.instant = "true";
    else delete host.dataset.instant;
    delete host.dataset.hintDismissed;
  };
  button.addEventListener("pointerenter", allow);
  button.addEventListener("pointerleave", leave);
  button.addEventListener("focus", allow);
  button.addEventListener("blur", dismiss);
  button.addEventListener("keydown", event => { if (event.key === "Escape") dismiss(); });
  return dismiss;
}
const muteButton = ui["voice-mute"];
const hideVoiceHint = wireStageTooltip(muteButton);
const hidePersonalizeHint = wireStageTooltip(ui.personalize);
muteButton.addEventListener("click", async () => {
  hideVoiceHint();
  state.muted = !state.muted;
  controls();
  if (state.muted && isPlaybackWork(state.work)) await command("stop_response", ui["voice-mute"]);
});

function composerSize() {
  const length = ui.question.value.length; // Same UTF-16 units as native maxlength.
  ui["question-count"].textContent = `${length}/2000`;
  ui["question-count"].dataset.nearLimit = String(length >= 1800);
  ui.question.style.height = "auto";
  ui.question.style.height = `${ui.question.scrollHeight + 2}px`;
  updateSend();
}
ui.question.addEventListener("input", () => {
  if (ui["capture-status"].dataset.tone === "error") clearCaptureStatus();
  composerSize();
});
ui.question.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || event.shiftKey || event.altKey || event.ctrlKey || event.metaKey
      || event.isComposing || event.keyCode === 229) return;
  event.preventDefault();
  if (!event.repeat && !ui.question.readOnly && ui.question.value.trim()) ui["query-form"].requestSubmit();
});
window.addEventListener("resize", composerSize);
composerSize();
ui["query-form"].addEventListener("submit", ask);
ui.send.addEventListener("click", (event) => {
  if (state.work?.kind === "query") {
    event.preventDefault();
    void command("stop_response");
  }
});
ui.new.addEventListener("click", () => command("new_query"));
ui.end.addEventListener("click", () => command("end_session"));
ui.retry.addEventListener("click", () => health({ retryAvatar: true }));
ui.personalize.addEventListener("click", () => {
  hidePersonalizeHint();
  openDialog(ui["character-dialog"]);
});
ui["close-characters"].addEventListener("click", () => void closeDialog(ui["character-dialog"]));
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
    render("Presentación", introduction, [], {
      heading: "Presentación", text: introduction, citations: [], number: null, announcement: true
    });
    void closeDialog(ui["character-dialog"]);
  } finally {
    state.changing = false;
    controls();
  }
  if (activeAvatar === id && state.session && state.health.voices?.length && !state.muted) {
    void speak({ intro: true, preparedAudio });
  }
});
ui.reset.addEventListener("click", async () => {
  pendingSession = null;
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
    composerSize();
    ui["query-form"].requestSubmit();
  });
}
function recoverCaptureSession(result) {
  if (!["session_expired", "session_not_found", "stale_generation"].includes(result?.code)) return;
  state.session = null;
  captureContexts.clear();
  resetView();
  setExpiry(null);
}

voiceInput = createVoiceInput({
  stopSpeech: async () => {
    if (isPlaybackWork(state.work)) await command("stop_response");
  },
  request: async (path, options) => {
    if (path.endsWith("/session")) {
      const {captureId, action} = JSON.parse(options.body);
      if (action === "reserve") {
        if (!(await ensureSession())) throw new Error("No se pudo iniciar la sesión.");
        if (!captureRequested) throw new Error("Grabación cancelada.");
        const data = {...token(), request_id:captureId};
        captureContexts.set(captureId, data);
        begin("capture", data);
      }
      const data = captureContexts.get(captureId);
      if (!data) return new Response(JSON.stringify({revision:0}));
      const response = await fetch("/api/voice/capture", {
        ...options,
        signal: AbortSignal.timeout(3000),
        body: JSON.stringify({...data, action}),
      });
      if (action === "cancel") captureContexts.delete(captureId);
      const result = await response.json().catch(() => ({}));
      if (response.ok) refreshExpiry(response);
      else if (action !== "cancel") recoverCaptureSession(result);
      return new Response(JSON.stringify({...result, error:result.message}), {status:response.status});
    }
    const id = options.headers["X-Capture-Id"];
    const data = captureContexts.get(id);
    if (!data) throw new Error("La captura ya terminó.");
    const response = await fetch("/api/voice/transcribe", {...options,
      headers:{...options.headers, "X-Kiosk-Correlation":JSON.stringify(data)}});
    const result = await response.json().catch(() => ({}));
    if (response.ok) refreshExpiry(response);
    else recoverCaptureSession(result);
    return new Response(JSON.stringify({...result, error:result.message}), {status:response.status});
  },
  onTranscript: (text, {captureId}) => {
    const data = captureContexts.get(captureId);
    if (!data || !state.session || state.session.session_id !== data.session_id
        || state.session.generation_epoch !== data.generation_epoch || state.work?.data.request_id !== captureId) return false;
    const draft = [ui.question.value.trim(), text].filter(Boolean).join(" ");
    if (draft.length > 2000) return false;
    ui.question.value = draft;
    composerSize();
    return true;
  },
  onState: ({phase, detail, limitExceeded = false}) => {
    ui.microphone.dataset.capturePhase = phase;
    if (phase === "preparing") captureRequested = true;
    if (["ready", "idle", "error"].includes(phase)) captureRequested = false;
    if (["ready", "idle", "error"].includes(phase) && state.work?.kind === "capture") {
      const id = state.work.data.request_id;
      cancelLocal();
      if (phase === "ready") captureContexts.delete(id);
    }
    const showError = phase === "error" || limitExceeded;
    ui["capture-status"].textContent = detail;
    ui["capture-status"].dataset.tone = showError ? "error" : "info";
    ui["capture-status"].classList.toggle("visually-hidden", !showError);
    captureControls?.onState(phase);
    controls();
  }
});
const captureControls = bindVoiceInputControls({button:ui.microphone, input:ui.question,
  voiceInput, getPhase:()=>ui.microphone.dataset.capturePhase || "idle",
  isBusy:()=>Boolean(state.changing || state.work?.kind === "query" || state.work?.kind === "capture"), windowTarget:window});
// The capture control may interrupt speech, but never another query or capture.
ui.microphone.addEventListener("click", event => event.preventDefault());
window.addEventListener("pagehide", () => {
  if (state.session) {
    pendingSession = token();
    rememberSession();
  }
  cancelLocal();
  resetView({ restoreAvatar: false });
  avatarChange += 1;
  avatar.dispose();
  state.session = null;
  setExpiry(null);
});
void health();
