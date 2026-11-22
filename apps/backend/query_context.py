"""Bounded Spanish follow-up resolution using the grounded session history."""

import re
import unicodedata

from ingestion.index import tokens

YEAR = re.compile(r"\b20\d{2}\b")
YEAR_ONLY = re.compile(r"(?:(?:y\s+)?(?:en|para|del)\s+)?(20\d{2})")
SECOND_QUESTION = re.compile(
    r"\?\s*¿|\s+y\s+(?=¿?\s*(?:dónde|donde|cuándo|cuando|cuál(?:es)?|cual(?:es)?|"
    r"qué|que|cuánto|cuanto|cómo|como)\b)", re.IGNORECASE,
)
FACET_WORDS = set(
    "abren abre abrieron admite apertura aplica cierra cierran cerraron cierre costo costos cuesta "
    "cuestan cuales cuanto cuantos debo depositar documentos donde entrega entrego etapa exige examen fecha "
    "fechas hace hacer horario horarios inscribo inscripcion inicio lugar necesito pago pagan pagar piden "
    "precio publica publican publicaron registro registrose requisitos resultados dura duracion total "
    "termina vencimiento vence favor puedes dime informacion consulto voy seria que".split()
)
ADMISSION = {"admision", "ingreso", "convocatoria", "aspirantes"}
REGISTRATION = {"registro", "registrarme", "registrarse", "registrar", "solicitud"}
SMALL_TALK = {
    "hola": "Hola. Puedo orientarte sobre carreras, admisión y servicios de la UPV. ¿Qué quieres consultar?",
    "buenos dias": "Buenos días. ¿Qué quieres consultar sobre la UPV?",
    "buenas tardes": "Buenas tardes. ¿Qué quieres consultar sobre la UPV?",
    "buenas noches": "Buenas noches. ¿Qué quieres consultar sobre la UPV?",
    "gracias": "Con gusto. ¿Tienes otra duda sobre la UPV?",
    "muchas gracias": "Con gusto. ¿Tienes otra duda sobre la UPV?",
    "adios": "Hasta luego. Pulsa Terminar sesión si ya acabaste tu consulta.",
    "hasta luego": "Hasta luego. Pulsa Terminar sesión si ya acabaste tu consulta.",
    "que puedes hacer": "Puedo ayudarte con información pública de la UPV, como carreras, admisión y ubicación. ¿Qué tema te interesa?",
}


def normalized(text):
    return "".join(char for char in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(char))


def conversation_reply(text):
    words = " ".join(re.findall(r"[^\W_]+", normalized(text)))
    return SMALL_TALK.get(words, SMALL_TALK.get(words.removeprefix("hola ")))


def split_question(text):
    return [part.strip(" ¿?\t\n") for part in SECOND_QUESTION.split(text) if part.strip(" ¿?\t\n")]


def _previous_question(history):
    for turn in reversed(history):
        if conversation_reply(turn["question"]):
            continue
        if turn.get("status", "answered") == "answered" and len(split_question(turn["question"])) == 1:
            return turn["question"]
        break
    return ""


def _topic(previous, terms):
    words = set(tokens(previous))
    if words & ADMISSION:
        if words & REGISTRATION and not terms & {"examen", "resultados", "inscripcion"}:
            return "del registro de aspirantes de admisión"
        if "examen" in words and not terms & {"registro", "resultados", "inscripcion"}:
            return "del examen de admisión"
        return "de la convocatoria de admisión"
    if words & {"oferta", "carreras", "carrera", "estudiar"}:
        return "de la oferta educativa de la UPV"
    if portals := words & {"eclass", "siisu"}:
        return "de " + " y ".join(sorted(portals))
    anchors = [word for word in dict.fromkeys(tokens(previous))
               if word not in FACET_WORDS and not word.isdecimal()][:7]
    return "sobre " + " ".join(anchors) if anchors else ""


def resolve_followup(text, history):
    """Return the effective query, or None when an elliptical turn lacks a topic."""
    text = re.sub(r"^\s*(?:hola|buenos d[ií]as|buenas tardes|buenas noches)\s*[,]\s*", "",
                  text, flags=re.IGNORECASE)
    plain = normalized(text).strip(" ¿?¡!.\n\t")
    terms = set(tokens(text))
    previous = _previous_question(history)
    year_only = YEAR_ONLY.fullmatch(plain)
    if year_only:
        if not previous:
            return None
        year = year_only[1]
        return YEAR.sub(year, previous) if YEAR.search(previous) else f"{previous.rstrip('?')} de {year}?"

    substantive = {term for term in terms if term not in FACET_WORDS and not term.isdecimal()}
    introduced = re.match(r"^y\s+", plain) is not None
    bare_question = re.match(r"^(?:cuando|cuanto|donde|que|cual)\b", plain) is not None
    if substantive or not (introduced or bare_question) or len(split_question(text)) != 1:
        return text
    if not previous or not (topic := _topic(previous, terms)):
        return None
    years = YEAR.findall(text) or YEAR.findall(previous)
    suffix = f" {years[-1]}" if years and not YEAR.search(text) and not terms & {
        "actual", "actualmente", "hoy", "proximo", "proxima", "siguiente", "vigente",
    } else ""
    bare = re.sub(r"^y\s+", "", text.strip(" ¿?"), flags=re.IGNORECASE)
    return f"¿{bare} {topic}{suffix}?"
