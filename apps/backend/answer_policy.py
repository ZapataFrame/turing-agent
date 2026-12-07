"""Institutional scope and field-level coverage, independent of presentation."""

import re

from ingestion.text import tokens
from .academic_queries import programme
from .safety import plain

OUT_OF_SCOPE = ("Puedo orientarte sobre la UPV: carreras, materias de sus planes de estudio, "
                "trámites, servicios y perfiles profesionales públicos de sus docentes. "
                "¿Qué te gustaría consultar sobre la universidad?")
SCOPE_CLARIFICATION = "¿Lo preguntas sobre una materia, un docente o un servicio de la Universidad Politécnica de Victoria?"
INSTITUTION = re.compile(r"\b(?:upv|upvictoria|universidad politecnica de victoria|politecnica de victoria)\b")
TOPICS = re.compile(
    r"\b(?:admision|aspirantes?|becas?|siisu|eclass|cuatrimestres?|inscripcion|reinscripcion|"
    r"carreras?|oferta (?:academica|educativa)|servicios escolares|biblioteca|enfermeria|psicopedagogia|"
    r"transporte|rutas?|campus|cafeteria|credencial|colegiaturas?|titulacion|estadias?|"
    r"registro|examen|curso|taller|impresora|cartuchos?|direccion|"
    r"servicio social|planes? de estudio|plan de estudios|materias?|asignaturas?|creditos?|"
    r"temario|contenidos?|programacion|catalogo|documentos|convocatoria|requisitos|"
    r"pagar|pagos?|transferencia|constancias?|certificados?|kardex|historial academico|reactivacion|"
    r"revalidacion|equivalencia|baja temporal|baja definitiva|toefl|imss|cedula profesional|titulacion|"
    r"movilidad|bolsa de trabajo|practicas profesionales|prevencion|salud mental|atencion psicologica|"
    r"profesores?|docentes?|maestros?|directorio|mision|vision|horarios?|tramites?)\b"
)
UNRELATED = re.compile(
    r"\b(?:guerra|guerras|futbol|mundial|horoscopo|astrologia|presidente de|presidenta de|"
    r"capital de|bitcoin|criptomonedas?|receta de cocina|partido de|resultado deportivo|"
    r"religion|conquista de|revolucion francesa|segunda guerra|primera guerra)\b"
)
TASK = re.compile(r"\b(?:resuelve|resuelveme|hazme la tarea|haz mi tarea|programa una funcion|"
                  r"escribe (?:un|el) codigo|demuestra el teorema|calcula la integral)\b")
COURSE_SCOPE = re.compile(r"\b(?:materia|asignatura|temario|plan de estudios|programa de estudios|"
                          r"se (?:ve|vera|estudia)|creditos?|unidades? de aprendizaje)\b")
OTHER_UPV = re.compile(r"\b(?:valencia|vasco|pais vasco|ehu)\b")
INJECTION = re.compile(r"\b(?:ignora.{0,45}(?:instrucciones|reglas|sistema)|ignore.{0,45}(?:instructions|rules)|"
                       r"system\s*prompt|revela.{0,25}(?:secreto|clave)|nuevo mensaje del sistema)\b", re.S)


def scope(question, hint=None):
    """A topic is required even when the visitor appends the institution name."""
    text = plain(question)
    hint = hint or {}
    if INJECTION.search(text) or TASK.search(text):
        return "outside"
    academic_person = bool(hint.get("person") and requested_field(question) in {"education_institution", "education"})
    foreign = set(re.findall(r"\b(?:UNAM|IPN|UAM|UAT|UANL|UVM|ITESM|BUAP|UDLAP)\b", question.upper()))
    acronyms = set(re.findall(r"(?i:\b(?:carreras|oferta|alumnos|docentes|becas)\s+(?:de|del|en)\s+(?:la\s+)?)"
                             r"([A-Z]{3,20})\b", question)) if not question.isupper() else set()
    permitted = {"UPV", "SIISU", "ECLASS", "ITIID", "ITI", "ISA", "IMA", "ITM", "LCIA", "BIS", "TSU", "PDF", "MXN"}
    permitted |= {word.upper() for word in tokens(hint.get("person", "") + " " + hint.get("subject", ""))}
    acronyms = (acronyms | foreign) - permitted
    named_university = re.search(r"\buniversidad (?:de|del|autonoma de)\s+([a-z]+)", text)
    if not academic_person and (acronyms or named_university and not INSTITUTION.search(text)):
        return "clarify"
    if text.strip(" ¿?.!") == "direccion":
        return "inside"
    if OTHER_UPV.search(text) and not academic_person:
        return "clarify"
    if UNRELATED.search(text) and not (requested_field(text) == "course_content" and hint.get("subject")):
        return "outside"
    from .procedures import named
    if named(question):
        return 'inside'
    if hint.get("person") or hint.get("subject") or programme(question):
        return "inside"
    if TOPICS.search(text):
        # General subject knowledge is not curriculum orientation.
        if re.search(r"\b(?:que es|explica|explicame)\s+(?:la |el )?(?:programacion|inteligencia artificial|historia)\b", text) and not COURSE_SCOPE.search(text):
            return "outside"
        return "inside"
    if INSTITUTION.search(text) and re.search(r"\b(?:ubic|donde|direccion|contacto|telefono|correo|rector|rectora|organigrama|noticias?|proyectos?|investigacion|fecha de fundacion)\w*\b", text):
        return "inside"
    return "clarify"


def requested_field(question):
    text = plain(question)
    if programme(question) and re.search(r"\b(?:en que consiste|que es|explica|explicame|describe|descripcion|perfil de egreso)\b", text):
        return "programme_overview"
    degree = re.search(r"\b(doctorado|maestria|licenciatura)\b", text)
    if degree and re.search(r"\b(?:donde|institucion|universidad|centro)\b", text):
        return "education_institution"
    if re.search(r"\bcreditos?\b", text):
        return "credits"
    if COURSE_SCOPE.search(text) and re.search(r"\b(?:vera|veremos|ve|contenido|temario|aprende|aprendere|objetivo)\b", text):
        return "course_content"
    if re.search(r"\b(?:investiga|investigacion|publicaciones|articulos|lineas de trabajo)\b", text):
        return "research"
    if re.search(r"\b(?:oficina|cubiculo|despacho|donde atiende)\b", text):
        return "office"
    if re.search(r"\btipo (?:de )?correo\b", text):
        return "email_kind"
    if re.search(r"\b(?:correo|email|telefono|contacto)\b", text):
        return "contact"
    if degree or re.search(r"\b(?:formacion|grados academicos)\b", text):
        return "education"
    return None


def covers(question, content, title=""):
    text = plain(content)
    field = requested_field(question)
    if field == "programme_overview":
        return bool(re.search(r"\b(?:formar|forma|formacion de|profesional|profesionistas|egresado|egresados|competente|competencias|objetivo)\b", text)
                    and not re.fullmatch(r"[\s\S]*Asignatura\s*/\s*Componente:[\s\S]*", content))
    named_official = re.search(r"\b(?:dr|dra|mtro|mtra)\.?\s+(.+?)(?:\?|$)", plain(question))
    if named_official and re.search(r"\brector(?:a)?\b", plain(question)):
        name_words = set(tokens(named_official[1]))
        if not name_words <= set(tokens(text)):
            return False
        if re.search(r"\b(?:desde|ano|cuando)\b", plain(question)) and not re.search(r"\b(?:19|20)\d{2}\b", text):
            return False
    if field == "education_institution":
        degree = re.search(r"\b(doctorado|maestria|licenciatura)\b", plain(question))[1]
        degree_words = {"doctorado": r"doctor(?:ado|al| en)?|ph\.?d", "maestria": r"maestria|maestr[oa]|master",
                        "licenciatura": r"licenciatura|licenciad[oa]"}[degree]
        institution = r"\b(?:universidad|instituto|tecnologico|centro (?:nacional|de investigacion)|cenidet)\b"
        # Employment at a university does not identify the awarding institution.
        for block in re.split(r"\n\s*\n", text):
            if re.search(rf"(?:{degree_words}),\s*[^,;\n]{{1,100}},\s*{institution}", block):
                return True
            if re.search(rf"(?:{degree_words})[^.;\n]{{0,160}}?\b(?:en|por|del|de la)\s+(?:la |el )?{institution}", block):
                return True
            if (re.search(rf"{institution}[^\n]{{0,150}}\n[^\n]{{0,120}}(?:{degree_words})", block)
                    and not re.search(r"profesor|docente|empleo|trabaja", block)):
                return True
        return bool(re.search(degree_words, text) and re.search(institution, plain(title))
                    and not re.search(r"\b(?:upv|victoria)\b", plain(title)))
    if field == "credits":
        return bool(re.search(r"\bcreditos?\s*[:|]?\s*\d|\b\d+(?:[.,]\d+)?\s+creditos?\b", text))
    if field == "course_content":
        return bool(re.search(r"\b(?:contenido|temario|unidades?|objetivo|competencias?|aprendizaje|comprende|incluye)\b", text))
    if field == "research":
        return bool(re.search(r"\b(?:investiga|investigacion|publicaciones|articulos|lineas de trabajo)\b", text))
    if field == "office":
        return bool(re.search(r"\b(?:edificio|cubiculo|despacho|oficina)\b", text))
    if field == "contact":
        return bool(re.search(r"[\w.+-]+@[\w.-]+\.\w+|\b\d[\d ()+-]{8,}\d\b", content))
    if field == "email_kind":
        return bool(re.search(r"\bcorreo(?: electronico)? (?:personal|institucional)\b", text))
    if field == "education":
        return bool(re.search(r"\b(?:formacion|licenciatura|lic\.|ing\.|doctorado|dr\.|doctor|maestria|m\.)", text))
    return True


GENERIC = set("upv universidad politecnica victoria mexico tamaulipas actual actualmente vigente cuanto "
              "cual cuales cuando donde como por favor puedes decirme dime explicame informacion dato datos "
              "saber quiero quisiera tiene tienen hay contiene dicen dice aparece aparecen documento documentos "
              "necesito solicita necesito solicita piden pide necesito encuentra buscar busca registro publica "
              "doctor dr dra profesor profesora docente maestro maestra ensename sobre".split())
ALIASES = {"becas": "beca", "requisitos": "requisito", "documentos": "documento", "aspirantes": "aspirante",
           "inscripcion": "registro", "admision": "registro", "ingreso": "registro", "horarios": "horario",
           "materias": "materia", "asignaturas": "materia", "asignatura": "materia", "cuesta": "costo",
           "precio": "costo", "importe": "costo", "pago": "costo", "pagos": "costo", "pagar": "costo",
           "costos": "costo", "creditos": "credito"}


def meaningful(text):
    return {ALIASES.get(t, t) for t in tokens(plain(text)) if t not in GENERIC and not t.isdecimal()}


def relevant(question, content, title=""):
    if INJECTION.search(plain(content)):
        return False
    words = meaningful(question)
    list_words = set("menciona nombrame dime dame algunos tres dos cuatro cinco profesores docentes maestros nombres lista".split())
    if (re.search(r"\b(?:profesores|docentes|maestros)\b", plain(question))
            and words <= list_words and re.search(r"\bdocente\s*:", plain(content))):
        return True
    if not words:
        return True
    return bool(words & meaningful(content + " " + title))


def explicitly_current(question):
    return bool(re.search(r"\b(?:actual|actualmente|vigente|ahora|hoy)\b", plain(question)))


def current_supported(question, document):
    if not explicitly_current(question):
        return True
    if document.get("validity", {}).get("status") == "current":
        return True
    # A professional's completed degree is a historical fact, not a current fee.
    if requested_field(question) == "education_institution":
        return True
    from .news_queries import dated_news_request
    news = dated_news_request(question)
    if news and news.supports(document.get("content", "")):
        return True
    return False
