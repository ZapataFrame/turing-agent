"""Resolve narrowly scoped questions against verified public webpages."""

import re

from ingestion.index import tokens
from scripts.check_m1_artifacts import ROOT, read_json
from scripts.corpus_review import document_digest
from .query_context import normalized

UPV = set("upv universidad politecnica victoria".split())
QUESTION_WORDS = set("informacion info dime menciona enumera lista saber quiero cuales cuantos".split())
PROGRAM_WORDS = {"carrera", "carreras", "oferta", "educativa", "programa", "programas", "academicos"}
FACULTY_WORDS = {"profesores", "docentes", "maestros"}
ADMISSION_WORDS = {"admision", "ingreso", "aspirantes", "convocatoria", "proceso"}
NAVIGATION_WORDS = {"publica", "publican", "pagina", "sitio", "enlace", "veo", "ver", "encuentro", "consulto"}
REGISTRATION_WORDS = {"registro", "registrarme", "inscribo", "registrar"}
CAMPUS_WORDS = {"direccion", "ubicacion", "domicilio", "mapa"}
CAMPUS_VERBS = {"queda", "ubica", "ubicada", "ubicado", "encuentra", "localiza", "llego", "llegar", "voy", "ir"}


def is_campus_location(question):
    """Recognize general campus directions without substituting an office or a historical address."""
    words = set(tokens(question))
    names_campus = bool(words & {"upv", "universidad", "politecnica", "campus"})
    if "victoria" in words and not names_campus:
        return False
    topic = words - UPV - QUESTION_WORDS - {
        "hola", "puedes", "podrias", "puedo", "dame", "dar", "darme", "das",
        "decir", "decirme", "dices", "indicar", "pasame", "pasa", "favor", "consultar",
    }
    if topic - CAMPUS_WORDS - CAMPUS_VERBS - {"campus", "general", "postal", "fisica", "completa"}:
        return False
    if topic & CAMPUS_WORDS:
        return True
    return bool(names_campus and re.search(
        r"\b(?:donde|como llegar|como llego|como puedo llegar)\b", normalized(question),
    ))


def reference_keys(terms):
    """Match whole intents, leaving qualified questions to document search."""
    topic = terms - UPV - QUESTION_WORDS
    if (topic & {"carrera", "carreras", "oferta", "programas"}
            and topic <= PROGRAM_WORDS | {"aparecen", "ofrece", "ofertan", "tiene", "imparte"}):
        return ("programs",)
    if topic & ADMISSION_WORDS and topic & NAVIGATION_WORDS and topic <= ADMISSION_WORDS | NAVIGATION_WORDS:
        return ("admissions",)
    if (topic & FACULTY_WORDS and topic <= FACULTY_WORDS | {"nombres", "3", "tres"}
            and "cuantos" not in terms):
        return ("faculty", "faculty-news")
    if "eclass" in topic and topic <= {"eclass", "sirve", "funciona", "portal", "pagina", "publica"}:
        return ("eclass",)
    if "siisu" in topic and topic <= {"siisu", "puede", "consultar", "pagina", "publica", "portada", "sirve"}:
        return ("siisu",)
    if topic & {"ubicacion", "direccion", "mapa", "queda", "ubica"} and topic <= {
        "ubicacion", "direccion", "mapa", "queda", "ubica", "campus", "general",
    }:
        return ("campus",)
    return ()


class PublicReferences:
    def __init__(self):
        self.documents = read_json(ROOT / "config/kiosk-references.json")
        self.fragments = {
            key: ("fragment-web-" + document_digest(document)[:32], document)
            for key, document in self.documents.items()
        }

    def match(self, question):
        words = set(tokens(question))
        keys = reference_keys(words)
        if (re.match(r"^[¿\s]*donde\b", normalized(question))
                and words & REGISTRATION_WORDS
                and words <= ADMISSION_WORDS | UPV | REGISTRATION_WORDS | {"puedo", "debo"}):
            keys = ("admissions",)
        return [self.fragments[key] for key in keys]
