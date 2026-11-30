"""Bounded Spanish follow-up resolution using the grounded session history."""

import re
import unicodedata

from .academic_queries import programme, intent, expand_programme_abbreviations
from .query_plan import normalize_question, plan_question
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


def social_kind(text):
    """Classify complete social turns, never a greeting followed by a factual query."""
    words = " ".join(re.findall(r"[^\W_]+", normalized(text)))
    greeting = r"(?:buenos dias|buenas tardes|buenas noches|que onda|hola|hey|buenas|saludos)"
    stripped = re.sub(rf"^{greeting}\s+(?:y\s+)?", "", words)
    identity = {"como te llamas", "cual es tu nombre", "quien eres", "dime tu nombre",
                "me dices tu nombre", "como te puedo llamar"}
    if words in identity or stripped in identity:
        return "identity"
    if stripped in {"que puedes hacer", "en que me puedes ayudar", "como me puedes ayudar"}:
        return "capabilities"
    if stripped in {"como estas", "que tal", "que tal estas", "como te va", "todo bien"}:
        return "check_in"
    if re.fullmatch(greeting + r"(?: (?:a todos|desde la upv|desde upv|desde la universidad|de nuevo|"
                    r"amigo|amiga|amigos|amigas|asistente|jaguar chibi|jaguar upv|mika turing|panterita))?", words):
        return "greeting"
    if words in {"gracias", "muchas gracias", "gracias me salvaste", "muchas gracias me salvaste"}:
        return "thanks"
    if words in {"adios", "hasta luego", "nos vemos", "hasta pronto"}:
        return "goodbye"
    return None


def conversation_reply(text):
    words = " ".join(re.findall(r"[^\W_]+", normalized(text)))
    replies = {
        "identity": "Soy el asistente virtual de la UPV. ¿En qué puedo ayudarte?",
        "capabilities": SMALL_TALK["que puedes hacer"],
        "check_in": "¡Todo listo para conversar! ¿Cómo te va a ti?",
        "greeting": SMALL_TALK["hola"],
        "thanks": SMALL_TALK["gracias"],
        "goodbye": SMALL_TALK["adios"],
    }
    return replies.get(social_kind(text)) or SMALL_TALK.get(words)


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
    if {"servicios", "escolares"} <= words:
        return "de Servicios Escolares"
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
    text = expand_programme_abbreviations(normalize_question(text))
    text = re.sub(r"^\s*(?:hola|buenos d[ií]as|buenas tardes|buenas noches)\s*[,]\s*", "",
                  text, flags=re.IGNORECASE)
    plain = normalized(text).strip(" ¿?¡!.\n\t")
    terms = set(tokens(text))
    previous_turn = next((turn for turn in reversed(history) if not conversation_reply(turn["question"])), None)
    if previous_turn and plan_question(previous_turn["question"]).topic == "becas":
        stage_words = {"nuevo","ingreso","reinscripcion","estudiante","soy","continuidad","tsu","licenciatura","primera","vez"}
        if terms and terms <= stage_words:
            return "como solicito una beca para " + text
    # Preserve an explicitly named programme even when no answer was found.
    # Only use the immediately preceding topical turn; never guess a programme.
    if intent(text) and not programme(text) and not terms & {"curso", "taller", "beca", "credencial", "maestria", "doctorado", "posgrado", "servicio", "social"}:
        previous_turn = next((turn for turn in reversed(history) if not conversation_reply(turn["question"])), None)
        name = programme(previous_turn["question"]) if previous_turn else None
        elliptical = {"cuanto","cuantos","dura","duran","duracion","tiempo","carrera","cuatrimestre","cuatrimestres",
                      "materias","asignaturas","lleva","llevo","tiene","primer","primero","segundo","tercer","tercero",
                      "cuarto","quinto","sexto","septimo","octavo","noveno","decimo","estadia","estadias","hace",
                      "hago","hacemos","realiza","realizo","realizan","cuando","periodo","total","seria","son"}
        if name and not {word for word in terms if not word.isdecimal()} - elliptical:
            return text.rstrip(' ?¿') + ' en ' + name + '?'
        if terms & {"cuatrimestre", "cuatrimestres", "materias", "asignaturas", "estadia"}:
            return None
    if re.search(r'^(?:y\s+)?(?:a que hora|en que horario)', plain):
        last = next((turn for turn in reversed(history) if not conversation_reply(turn["question"])), None)
        previous_topic = plan_question(last["question"]).topic if last else ""
        if previous_topic in {"servicios escolares","biblioteca","idiomas","enfermeria","psicopedagogia"} and not plan_question(text).topic:
            return text.rstrip(' ?¿') + ' de ' + previous_topic + '?'
        # An unqualified follow-up must not turn into a search across all offices.
        if not substantive_location(text):
            return None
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


def substantive_location(text):
    return bool(set(tokens(text)) & {"biblioteca", "finanzas", "cafeteria", "enfermeria", "servicios", "idiomas"})
