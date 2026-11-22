"""Produce controlled text and citations from model-selected evidence segments."""

import json
import re
from datetime import UTC, datetime

from jsonschema import Draft202012Validator

from ingestion.index import tokens
from scripts.check_m1_artifacts import ROOT

OUTPUT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["picks", "status"],
    "properties": {
        "picks": {"type": "array", "maxItems": 6, "uniqueItems": True,
                  "items": {"type": "integer", "minimum": 1}},
        "status": {"enum": ["answered", "no_evidence", "needs_clarification", "conflict"]},
    },
}
OUTPUT = Draft202012Validator(OUTPUT_SCHEMA)
NO_EVIDENCE = "La información pública disponible no permite responder esa pregunta."
CLARIFICATION = "¿Puedes precisar el tema, la plataforma o el periodo de tu consulta?"
CURRENT_TERMS = frozenset(
    "actual actuales actualmente vigente vigentes abierto abierta abiertas abiertos "
    "ahora hoy proximo proxima proximos proximas siguiente abre abrir".split()
)
PUBLIC_SCOPE = "El kiosco ofrece orientación pública. No puede consultar datos privados ni operar cuentas."
RESTRICTED_TOPICS = {"calificacion", "calificaciones", "matricula", "matriculas", "expediente", "expedientes"}
ACCOUNT_TASKS = {"entra", "entrar", "opera", "operar", "completa", "completar", "inicia", "iniciar"}
ABBREVIATIONS = {"dr.", "dra.", "mtro.", "mtra.", "lic.", "av.", "km.", "c.", "p."}
PORTALS = {"eclass", "siisu"}
ADMISSION_STAGES = {"admision", "convocatoria", "registro", "solicitud", "inscripcion", "examen", "resultados"}


def passages(text):
    start = 0
    for match in re.finditer(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÜÑ¿¡])", text):
        segment = text[start:match.start()]
        if segment.rsplit(None, 1)[-1].casefold() not in ABBREVIATIONS:
            yield segment
            start = match.end()
    yield text[start:]


def preferred_sources(matches, terms, years):
    if years:
        dated = [(key, doc) for key, doc in matches if years & set(
            re.findall(r"20[0-9]{2}", doc["validity"]["applicable_period"] or ""))]
        if dated:
            matches = dated
    if len(terms & PORTALS) == 1 and not terms & ADMISSION_STAGES:
        portal = [(key, doc) for key, doc in matches if terms & PORTALS & set(tokens(doc["title"]))]
        if portal:
            matches = portal
    if terms & {"noticia", "boletin"}:
        articles = [(key, doc) for key, doc in matches if doc["published_at"] is not None]
        if articles:
            matches = articles
    return matches


class InvalidAnswer(ValueError):
    pass


class InvalidReference(InvalidAnswer):
    pass


def utc_stamp(value=None):
    return (value or datetime.now(UTC)).astimezone(UTC).isoformat().replace("+00:00", "Z")


def citation(fragment, document):
    return {
        "citation_id": "citation-" + fragment.removeprefix("fragment-"),
        "fragment_id": fragment,
        "document_id": document["document_id"],
        "document_version": document["version"],
        "title": document["title"],
        "publisher": document["publisher"],
        "source_type": document["source_type"],
        "source_url": document["source_url"],
        "source_location": document["provenance"]["source_location"],
        "consulted_at": utc_stamp(datetime.fromisoformat(document["retrieved_at"])),
        "published_on": document["published_at"],
        "validity": document["validity"]["status"],
    }


class Conversation:
    def __init__(self, index, model, top_k=2, *, pdf_knowledge=None):
        self.index = index
        self.model = model
        self.top_k = top_k
        self.pdf_knowledge = pdf_knowledge
        self.prompt = (ROOT / "prompts/answer-selection.txt").read_text(encoding="utf-8")

    async def answer(self, text, history):
        context = history[-2:]
        terms = set(tokens(text))
        personal = "mi" in text.casefold().split()
        private_exam = personal and "examen" in terms and bool(terms & {"asigno", "personal", "cita"})
        if (terms & RESTRICTED_TOPICS or private_exam
                or (personal and "cuenta" in terms and terms & ACCOUNT_TASKS)):
            return "no_evidence", PUBLIC_SCOPE, []
        years = {term for term in terms if re.fullmatch(r"20[0-9]{2}", term)}
        broad_access = terms in ({"ingreso"}, {"acceso"})
        broad_deadline = bool(terms & {"fecha", "fechas"} and terms & {"ingreso", "entrar"}
                              and not terms & ADMISSION_STAGES and not years)
        if not context and (broad_access or broad_deadline):
            return "needs_clarification", CLARIFICATION, []
        needs_current = bool(terms & CURRENT_TERMS) or (
            years and min(map(int, years)) > datetime.now(UTC).year
        )
        generation = None
        if self.pdf_knowledge is not None:
            matches, generation = await self.pdf_knowledge.retrieve(
                text, self.top_k, years, needs_current,
            )
        else:
            matches = self.index.search(text, self.top_k)
            if not matches and context:
                matches = self.index.search(context[-1]["question"], self.top_k)
            if needs_current:
                matches = [(key, doc) for key, doc in matches if doc["validity"]["status"] == "current"]
            matches = preferred_sources(matches, terms, years)
        if not matches:
            return "no_evidence", NO_EVIDENCE, []
        documents = dict(matches)
        segments = {}
        for fragment, document in matches:
            for sentence in passages(document["content"]):
                segments[len(segments) + 1] = (fragment, sentence)
        evidence = [
            {"index": key, "text": sentence, "title": documents[fragment]["title"],
             "period": documents[fragment]["validity"]["applicable_period"],
             "validity": documents[fragment]["validity"]["status"]}
            for key, (fragment, sentence) in segments.items()
        ]
        messages = [
            {"role": "system", "content": self.prompt},
            {"role": "user", "content": json.dumps(
                {"evidence": evidence, "recent_turns": context, "question": text}, ensure_ascii=False)},
        ]
        result = await self.model.chat(messages, OUTPUT_SCHEMA)
        if not OUTPUT.is_valid(result) or any(type(pick) is not int for pick in result["picks"]):
            raise InvalidAnswer("Invalid response structure")
        status, picks = result["status"], result["picks"]
        if status in {"no_evidence", "needs_clarification"}:
            if picks:
                raise InvalidAnswer("A non-answer cannot select evidence")
            return status, CLARIFICATION if status == "needs_clarification" else NO_EVIDENCE, []

        if not picks or any(pick not in segments for pick in picks):
            raise InvalidReference("No matching evidence for a selected segment")
        expanded = set(picks)
        for pick in picks:
            key, sentence = segments[pick]
            if "respectivamente" in sentence.casefold() and pick - 1 in segments and segments[pick - 1][0] == key:
                expanded.add(pick - 1)
        selections = {}
        for pick in sorted(expanded):
            key, sentence = segments[pick]
            selections.setdefault(key, []).append(sentence)
        if status == "conflict" and len(selections) < 2:
            raise InvalidReference("A conflict requires separate sources")

        paragraphs = []
        for key, sentences in selections.items():
            document = documents[key]
            validity = document["validity"]
            qualified = ""
            if validity["status"] == "historical":
                qualified = f"Información histórica de {validity['applicable_period']}. "
            elif validity["status"] == "unknown":
                qualified = "La vigencia de esta información no está confirmada. "
            paragraphs.append(qualified + " ".join(sentences))
        if status == "conflict":
            paragraphs.insert(0, "La información disponible requiere contraste entre fuentes.")
        citations = [citation(key, documents[key]) for key in selections]
        if self.pdf_knowledge is not None and not self.pdf_knowledge.eligible(citations, generation):
            return "no_evidence", NO_EVIDENCE, []
        return status, "\n\n".join(paragraphs), citations
