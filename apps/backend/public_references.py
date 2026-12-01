"""Resolve general campus directions against the registered SIC reference."""

import hashlib
import json
import re

from ingestion.text import tokens
from .contracts import ROOT, read_json
from .query_context import normalized

UPV = set("upv universidad politecnica victoria".split())
QUESTION_WORDS = set("informacion info dime menciona enumera lista saber quiero cuales cuantos".split())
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


def campus_reference():
    document = read_json(ROOT / "config/campus-reference.json")
    canonical = json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    fragment = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]
    return "fragment-web-" + fragment, document
