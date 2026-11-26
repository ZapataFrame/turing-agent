import { Avatar } from "/avatar.js";

const byId = (id) => document.getElementById(id);
const ui = Object.fromEntries(
  ["session-tools", "new", "end", "campus", "answer", "answer-heading", "answer-text",
   "answer-actions", "sources", "citations", "query-form", "question", "send", "microphone",
   "stop", "status", "retry", "reset", "idle", "extend", "avatar", "credit",
   "voice-setting", "auto-speech", "introduce", "preview-notice", "presentation-settings",
   "avatar-settings", "avatar-grid", "avatar-extra", "avatar-frame", "avatar-file", "avatar-feedback",
   "audio-settings", "audio-extra", "voice-volume", "voice-select", "voice-sample",
   "active-voice", "active-voice-name", "extra-settings", "intro-status", "sample-status", "assistant-jump",
   "assistant-phase"]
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
  ready: "En espera", connecting: "Abriendo micrófono", listening: "Escuchando",
  transcribing: "Transcribiendo", processing: "Consultando", preparing: "Preparando voz", speaking: "Hablando"
};
const stoppedMessages = {
  query: "Consulta detenida.", capture: "Captura de voz detenida.", speech: "Lectura detenida.",
  intro: "Presentación detenida.", sample: "Muestra detenida."
};
const feedbackTimers = new Map();
let audioContext, audioWorklet, noticeTimer, expiryTimer;
let activeAvatar, avatarChange = 0;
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

function updateVoiceSummary() {
  ui["active-voice-name"].textContent = ui["voice-select"].selectedOptions[0]?.text ?? "";
}

function selectAvatarVoice(id) {
  const voiceId = state.health?.avatars?.find((item) => item.id === id)?.voice_id;
  if (voiceId && state.health?.voices?.some((item) => item.id === voiceId)) {
    ui["voice-select"].value = voiceId;
    updateVoiceSummary();
  }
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
  const recording = state.work?.kind === "capture" && state.work.capture;
  const locked = active || state.changing;
  ui["session-tools"].hidden = !state.session;
  ui.new.disabled = ui.end.disabled = state.changing;
  ui.send.disabled = locked;
  ui.question.readOnly = locked;
  ui.microphone.hidden = !state.health?.stt_ready && !recording;
  ui.microphone.disabled = state.changing || (active && !recording);
  ui.microphone.textContent = recording ? "Terminar grabación" : "Hablar";
  ui.microphone.setAttribute("aria-pressed", String(Boolean(recording)));
  ui.stop.hidden = !active;
  const hasVoices = Boolean(state.health?.voices?.length);
  const hasAvatars = Boolean(state.health?.avatar_ready);
  const introducing = state.work?.kind === "intro";
  ui["voice-setting"].hidden = !hasVoices;
  ui.introduce.hidden = !hasVoices;
  ui.introduce.disabled = locked && !introducing;
  ui.introduce.textContent = introducing ? "Detener presentación" : "Escuchar presentación";
  ui["active-voice"].hidden = !hasVoices;
  ui["assistant-jump"].hidden = ui["presentation-settings"].hidden = !hasAvatars && !hasVoices;
  ui["avatar-settings"].hidden = ui["avatar-extra"].hidden = !hasAvatars;
  ui["audio-settings"].hidden = ui["audio-extra"].hidden = !hasVoices;
  ui["voice-select"].disabled = locked;
  ui["avatar-file"].disabled = locked;
  for (const card of ui["avatar-grid"].querySelectorAll("button")) card.disabled = locked;
  const sampling = state.work?.kind === "sample";
  ui["voice-sample"].disabled = locked && !sampling;
  ui["voice-sample"].textContent = sampling ? "Detener muestra" : "Probar voz";
  const replay = ui["answer-actions"].querySelector("[data-speak]");
  if (replay) replay.disabled = locked;
}

function clearAnswer() {
  ui.answer.hidden = true;
  ui.sources.hidden = true;
  ui["answer-text"].textContent = "";
  ui.citations.replaceChildren();
  ui["answer-actions"].replaceChildren();
}

function clearQuery() {
  state.last = null;
  clearAnswer();
  ui.question.value = "";
  status("");
  status("", "info", ui["intro-status"]);
  status("", "info", ui["sample-status"]);
}

function resetView({ restoreAvatar = true } = {}) {
  clearQuery();
  avatarCatalogUnlocked = false;
  renderAvatarCatalog(state.health?.avatars || []);
  ui["auto-speech"].checked = true;
  ui["voice-volume"].value = "90";
  ui["voice-select"].selectedIndex = 0;
  updateVoiceSummary();
  ui["avatar-frame"].value = "portrait";
  ui["extra-settings"].open = ui["presentation-settings"].open = false;
  avatar.frame(false);
  ui["avatar-feedback"].textContent = "";
  ui["avatar-file"].value = "";
  const primary = initialAvatar();
  if (restoreAvatar && (activeAvatar !== primary?.id || avatar.pending)) {
    avatar.dispose();
    activeAvatar = undefined;
    updateAvatarSelection();
    if (primary) void showAvatar(primary.id);
  } else if (restoreAvatar && primary) {
    selectAvatarVoice(primary.id);
  }
}

function setExpiry(value) {
  clearTimeout(noticeTimer);
  clearTimeout(expiryTimer);
  ui.idle.hidden = true;
  if (!value) return;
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
    const avatars = state.health.avatars || [];
    const voices = state.health.voices || [];
    renderAvatarCatalog(avatars);
    const selectedVoice = ui["voice-select"].value;
    ui["voice-select"].replaceChildren(...voices.map(({ name, id }) => new Option(name, id)));
    ui["voice-select"].value = voices.some(({ id }) => id === selectedVoice)
      ? selectedVoice : voices[0]?.id ?? "";
    updateVoiceSummary();
    const primary = initialAvatar();
    if (primary && (!avatar.player?.model || retryAvatar)) void showAvatar(primary.id);
    if (!state.session && !state.work) {
      status(!state.health.evidence_ready ? "El catálogo de documentos aún no está listo."
        : !state.health.ollama_ready ? "El modelo local no está disponible. Prueba las consultas rápidas." : "", "warning");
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
      preview.alt = "";
      preview.width = 128;
      preview.height = 96;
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
  if (kind !== "capture") setExpiry(new Date(Date.now() + state.session.idle_timeout_seconds * 1000).toISOString());
  controls();
  return work;
}

function cancelLocal() {
  const work = state.work;
  state.work = null;
  work?.abort.abort();
  work?.dispose?.();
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

function link(label, url) {
  let parsed;
  try { parsed = new URL(url); } catch { return null; }
  if (parsed.protocol !== "https:" || parsed.username || parsed.password) return null;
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
    const reference = link(source.title, source.source_url);
    if (!reference) continue;
    const item = document.createElement("li");
    const metadata = document.createElement("span");
    metadata.className = "source-meta";
    metadata.textContent = [source.publisher, sourceValidity[source.validity], source.source_location].filter(Boolean).join(" · ");
    item.append(reference, metadata);
    ui.citations.append(item);
  }
  ui.sources.hidden = !ui.citations.childElementCount;
  ui["answer-heading"].focus();
}

async function showCampus(button) {
  if (state.work || state.changing) return;
  if (!(await ensureSession())) return;
  const snapshot = token();
  button.disabled = true;
  try {
    const data = await (await api("/api/campus")).json();
    if (state.session?.session_id !== snapshot.session_id || state.work || state.changing) return;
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
  const autoSpeech = ui["auto-speech"].checked && state.health?.voices?.length;
  const preparedAudio = autoSpeech ? sound().catch(() => null) : null;
  if (!(await ensureSession())) return;
  let evidencePending = false;
  state.last = null;
  clearAnswer();
  const work = begin("query", { ...token(), request_id: crypto.randomUUID() });
  work.sent = true;
  status("Consultando fuentes públicas…");
  assistantPhase("processing");
  const slow = setTimeout(() => {
    if (holds(work)) status("La consulta sigue en curso. Puedes detenerla e intentar una más específica.");
  }, 8000);
  try {
    const response = await api("/api/query", { json: { ...work.data, text }, signal: work.abort.signal });
    const result = await response.json();
    if (!holds(work) || Object.keys(work.data).some((key) => result[key] !== work.data[key])) return;
    refreshExpiry(response);
    ui.question.value = "";
    state.last = work.data;
    render(headings[result.status], result.text, result.citations);
    if (state.health?.voices?.length) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = "Escuchar respuesta";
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
  const voiceId = ui["voice-select"].value || "default";
  status("Preparando audio…", "info", feedback);
  assistantPhase("preparing");
  try {
    const context = await audio;
    if (!holds(work)) return;
    if (!context) throw new Error("Audio no disponible.");
    work.sent = true;
    const route = sample ? "sample" : intro ? "intro" : "speak";
    const response = await api("/api/voice/" + route, {
      json: { ...work.data, voice_id: voiceId }, signal: work.abort.signal
    });
    work.audioReady = true;
    const endAt = performance.now() + Number(response.headers.get("X-Kiosk-Speech-Remaining-Ms")) - 200;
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
    gain.gain.value = Number(ui["voice-volume"].value) / 100;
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

function wav(samples) {
  const bytes = new ArrayBuffer(44 + samples.length * 2);
  const header = new DataView(bytes);
  const tag = (at, value) => [...value].forEach((char, i) => header.setUint8(at + i, char.charCodeAt(0)));
  tag(0, "RIFF");
  header.setUint32(4, bytes.byteLength - 8, true);
  tag(8, "WAVE");
  tag(12, "fmt ");
  header.setUint32(16, 16, true);
  header.setUint16(20, 1, true);
  header.setUint16(22, 1, true);
  header.setUint32(24, 16000, true);
  header.setUint32(28, 32000, true);
  header.setUint16(32, 2, true);
  header.setUint16(34, 16, true);
  tag(36, "data");
  header.setUint32(40, samples.length * 2, true);
  samples.forEach((sample, i) => header.setInt16(44 + i * 2, Math.max(-1, Math.min(1, sample)) * 32767, true));
  return bytes;
}

async function transcribe(work, chunks, length, rate) {
  const ctx = new OfflineAudioContext(1, Math.ceil(length * 16000 / rate), 16000);
  const track = ctx.createBuffer(1, length, rate);
  let offset = 0;
  for (const chunk of chunks) {
    track.copyToChannel(chunk, 0, offset);
    offset += chunk.length;
  }
  const source = ctx.createBufferSource();
  source.buffer = track;
  source.connect(ctx.destination);
  source.start();
  const samples = (await ctx.startRendering()).getChannelData(0);
  if (!holds(work)) return;
  const energy = samples.reduce((sum, sample) => sum + sample * sample, 0) / samples.length;
  if (energy < 0.000001) {
    status("No se detectó voz. Intenta de nuevo o escribe la consulta.", "warning");
    return;
  }
  work.sent = true;
  const headers = {
    "Content-Type": "audio/wav", "X-Schema-Version": work.data.schema_version,
    "X-Kiosk-Id": work.data.kiosk_id, "X-Session-Id": work.data.session_id,
    "X-Request-Id": work.data.request_id, "X-Generation-Epoch": String(work.data.generation_epoch)
  };
  const response = await api("/api/voice/transcribe", { body: wav(samples), headers, signal: work.abort.signal });
  const result = await response.json();
  if (!holds(work) || Object.keys(work.data).some((key) => result[key] !== work.data[key])) return;
  refreshExpiry(response);
  if (result.text) ui.question.value = result.text;
  status(result.text ? "Revisa la transcripción antes de consultar." : "No se reconocieron palabras.",
         result.text ? "success" : "warning");
}

async function microphone() {
  if (state.work?.kind === "capture" && state.work.capture) {
    state.work.capture();
    return;
  }
  if (state.work || !state.health?.stt_ready || !(await ensureSession())) return;
  const work = begin("capture", { ...token(), request_id: crypto.randomUUID() });
  let stream;
  try {
    status("Abriendo micrófono…");
    assistantPhase("connecting");
    const context = await sound();
    const activity = await api("/api/session-activity", { json: token(), signal: work.abort.signal });
    if (!holds(work)) return;
    refreshExpiry(activity);
    audioWorklet ??= context.audioWorklet.addModule("/capture.js").catch((error) => {
      audioWorklet = undefined;
      throw error;
    });
    await audioWorklet;
    if (!holds(work)) return;
    stream = await navigator.mediaDevices.getUserMedia({
      video: false, audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true }
    });
    if (!holds(work)) return;
    const input = context.createMediaStreamSource(stream);
    const processor = new AudioWorkletNode(context, "capture", { channelCount: 1 });
    input.connect(processor).connect(context.destination);
    status("Escuchando. Pulsa Terminar grabación cuando acabes.");
    assistantPhase("listening");
    const chunks = [];
    let length = 0;
    await new Promise((resolve) => {
      let flushTimer;
      const finish = () => {
        clearTimeout(timer);
        clearTimeout(flushTimer);
        processor.port.close();
        input.disconnect();
        processor.disconnect();
        stream.getTracks().forEach((track) => track.stop());
        resolve();
      };
      const end = () => {
        work.capture = null;
        controls();
        assistantPhase("transcribing");
        status("Transcribiendo audio…");
        processor.port.postMessage("flush");
        flushTimer = setTimeout(finish, 500);
      };
      const timer = setTimeout(end, 25000);
      work.dispose = finish;
      work.capture = end;
      processor.port.onmessage = ({ data }) => {
        if (data === "done") finish();
        else if (length + data.length <= context.sampleRate * 26) {
          chunks.push(data);
          length += data.length;
        }
      };
      controls();
      if (document.activeElement === document.body) ui.microphone.focus({ preventScroll: true });
    });
    work.dispose = null;
    if (holds(work) && length) await transcribe(work, chunks, length, context.sampleRate);
    else if (holds(work)) status("No se capturó audio. Intenta de nuevo o escribe la consulta.", "warning");
  } catch (error) {
    if (holds(work)) status(error.code ? error.message
      : "No se pudo usar el micrófono. Puedes escribir la consulta.", "error");
  } finally {
    stream?.getTracks().forEach((track) => track.stop());
    if (state.work === work) {
      cancelLocal();
      ui.question.focus();
    }
  }
}

ui["query-form"].addEventListener("submit", ask);
ui.stop.addEventListener("click", () => command("stop_response"));
ui.new.addEventListener("click", () => command("new_query"));
ui.end.addEventListener("click", () => command("end_session"));
ui.microphone.addEventListener("click", microphone);
ui.introduce.addEventListener("click", () => {
  if (state.work?.kind === "intro") void command("stop_response", ui.introduce);
  else void speak({ intro: true,
    after: state.health?.evidence_ready ? "" : "El catálogo de documentos aún no está listo."
  });
});
ui.campus.addEventListener("click", () => showCampus(ui.campus));
ui.retry.addEventListener("click", () => health({ retryAvatar: true }));
ui["voice-sample"].addEventListener("click", () => {
  if (state.work?.kind === "sample") void command("stop_response", ui["voice-sample"]);
  else void speak({ sample: true });
});
ui["voice-select"].addEventListener("change", updateVoiceSummary);
ui["assistant-phase"].addEventListener("dblclick", () => {
  if (ui["assistant-phase"].dataset.phase !== "ready" || state.work || state.changing) return;
  avatarCatalogUnlocked = true;
  renderAvatarCatalog(state.health?.avatars || []);
  controls();
});
ui["avatar-grid"].addEventListener("click", async (event) => {
  const card = event.target.closest("button[data-avatar-id]");
  if (!card || !(await ensureSession())) return;
  const id = card.dataset.avatarId;
  if (id !== activeAvatar) void showAvatar(id);
});
ui["avatar-file"].addEventListener("change", async (event) => {
  const input = event.currentTarget;
  const file = input.files[0];
  input.value = "";
  if (!file) return;
  if (!file.name.toLowerCase().endsWith(".livliv") || !file.size || file.size > 25 * 1024 * 1024) {
    ui["avatar-feedback"].textContent = "Selecciona un archivo .livliv de hasta 25 MB.";
    return;
  }
  if (await ensureSession()) void showAvatar(null, file);
});
ui["avatar-frame"].addEventListener("change", (event) => avatar.frame(event.currentTarget.value === "face"));
ui["voice-volume"].addEventListener("input", (event) => {
  const gain = state.work?.gain;
  if (gain) gain.gain.setTargetAtTime(Number(event.currentTarget.value) / 100, audioContext.currentTime, .02);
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
