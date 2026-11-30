"""Produce controlled text and citations from model-selected evidence segments."""

import asyncio
import json
import re
from collections import Counter
from contextvars import ContextVar
from datetime import UTC, datetime

from jsonschema import Draft202012Validator

from ingestion.index import tokens
from scripts.check_m1_artifacts import ROOT

from .answer_facts import admission_facts, requested_fact, supports_fact
from .academic_queries import academic_answer, clean_table_line, intent, programme
from .pdf_knowledge import asks_for_offer, offer_programs
from .query_plan import readable_row
from .public_references import PublicReferences
from .query_context import conversation_reply, resolve_followup, split_question
from .ollama import OllamaTimeout, OllamaUnavailable
from .web_search import UnsafeSearch, WebSearchUnavailable
from .news_queries import dated_news_request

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
    "ahora hoy manana proximo proxima proximos proximas siguiente".split()
)
PUBLIC_SCOPE = "El kiosco ofrece orientación pública. No puede consultar datos privados ni operar cuentas."
RESTRICTED_TOPICS = {"calificacion", "calificaciones", "matricula", "matriculas", "expediente", "expedientes"}
ACCOUNT_TASKS = {"entra", "entrar", "opera", "operar", "completa", "completar", "inicia", "iniciar"}
ABBREVIATIONS = {"dr.", "dra.", "mtro.", "mtra.", "lic.", "av.", "km.", "c.", "p."}
PORTALS = {"eclass", "siisu"}
ADMISSION_STAGES = {"admision", "convocatoria", "registro", "solicitud", "inscripcion", "examen", "resultados"}
DURATION_TERMS = {"dura", "duracion", "durara", "duran"}
READER_CHARS = 2200
READER_SEGMENTS = 12
SELECTION_BUDGET_SECONDS = 35
WEB_DEADLINE = ContextVar("web_deadline", default=None)
EXPLICIT_DURATION = re.compile(
    r"\b(?:curso|taller) con duraci[oó]n de\s+"
    r"(\d+(?:[.,]\d+)?\s+(?:horas?|d[ií]as?|semanas?|mes(?:es)?|a[ñn]os?))\b",
    re.IGNORECASE,
)


def passages(text):
    start = 0
    for match in re.finditer(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÜÑ¿¡])", text):
        segment = text[start:match.start()]
        if segment.rsplit(None, 1)[-1].casefold() not in ABBREVIATIONS:
            yield segment
            start = match.end()
    yield text[start:]


def reader_passages(matches, question, fact_kind):
    # General explanations need a small set of focused excerpts on the local
    # CPU. Explicit fields and lists keep their separate complete-row readers.
    char_budget = READER_CHARS if fact_kind else 1000
    segment_budget = READER_SEGMENTS if fact_kind else 6
    candidates = []
    for fragment, document in matches:
        # Ingested PDF blocks and table rows retain newline separators.
        sentences = [sentence for block in document["content"].splitlines() if block.strip()
                     for sentence in passages(clean_table_line(block))]
        if fact_kind:
            relevant = {i for i, sentence in enumerate(sentences) if supports_fact(sentence, fact_kind)}
            indices = sorted(relevant | {i - 1 for i in relevant if i})
        else:
            indices = range(len(sentences))
        candidates.extend((fragment, sentences[i]) for i in indices)
    # Tables with merged cells may repeat the same sentence across rows.
    seen, unique = set(), []
    for fragment, sentence in candidates:
        key = (dict(matches)[fragment].get("document_id", fragment), " ".join(sentence.split()))
        if key not in seen:
            seen.add(key)
            unique.append((fragment, sentence))
    candidates = unique

    if len(candidates) <= segment_budget and sum(len(sentence) for _, sentence in candidates) <= char_budget:
        return candidates

    terms = {term for term in tokens(question) if not term.isdecimal()}
    overlaps = [terms & set(tokens(sentence)) for _, sentence in candidates]
    frequency = Counter(term for words in overlaps for term in words)
    weights = [
        (sum(1 / frequency[word] for word in words), len(words))
        for words in overlaps
    ]
    included, remaining = set(), char_budget
    for i in sorted(range(len(candidates)), key=weights.__getitem__, reverse=True):
        if len(included) >= segment_budget:
            break
        sentence = candidates[i][1]
        if len(sentence) <= remaining:
            included.add(i)
            remaining -= len(sentence)
    return [candidate for i, candidate in enumerate(candidates) if i in included]


def conservative_fallback(segments, documents, question, fact_kind):
    """Return an exact excerpt only when the requested fact is narrowly covered."""
    if fact_kind is None:
        return []
    generic = set((
        "que cual cuales como cuando cuanto cuantos en de del la el los las un una "
        "para por y o me mi se es son era fue tiene tienen hay upv universidad politecnica victoria "
        "dime saber quiero puedes favor informacion dato datos ano anos"
    ).split())
    wanted = {term for term in tokens(question) if term not in generic and not term.isdecimal()}
    years = set(re.findall(r"\b20\d{2}\b", question))
    if len(wanted) < 2:
        return []
    matched = []
    for number, (fragment, sentence) in segments.items():
        observed = set(tokens(sentence))
        explicit_years = set(re.findall(r"\b20\d{2}\b", sentence))
        if (wanted <= observed and supports_fact(sentence, fact_kind)
                and (not years or explicit_years == years)):
            matched.append((number, fragment, sentence))
    # Multiple editions or alternative values need the selector or clarification.
    if len(matched) != 1:
        return []
    number, fragment, _ = matched[0]
    if documents[fragment]["validity"]["status"] == "unknown" and years:
        period = set(re.findall(r"\b20\d{2}\b", documents[fragment]["validity"].get("applicable_period") or ""))
        if period and not years <= period:
            return []
    return [number]


def course_duration(matches, question_terms):
    """Extract an explicit duration linked to a named course in its own passage."""
    topic = question_terms - {
        "cuanto", "cual", "dura", "duracion", "durara", "duran", "curso", "taller",
        "preparacion", "certificacion", "horas", "dias", "semanas", "meses", "anos",
        "upv", "universidad", "politecnica", "victoria",
    }
    results = {}
    for fragment, document in matches:
        content = document["content"]
        if topic and topic <= set(tokens(content)):
            for value in EXPLICIT_DURATION.findall(content):
                results.setdefault(value, (fragment, document))
    if len(results) == 1:
        value, (fragment, document) = next(iter(results.items()))
        period = document["validity"]["applicable_period"]
        qualifier = f" ({period})" if period else ""
        return (
            f"La convocatoria citada{qualifier} indica que el curso dura {value}.",
            citation(fragment, document),
        )
    return None


def cited_offers(matches, year):
    """Keep lists from different calls attributable to their own editions."""
    editions = {}
    for fragment, document in matches:
        programs = offer_programs(document["content"])
        if programs:
            title, names, sources = editions.setdefault(
                document["document_id"], (document["title"], {}, []),
            )
            names.update((tuple(tokens(name)), name) for name in programs)
            sources.append(citation(fragment, document))
    blocks, citations, seen = [], [], set()
    for title, names, sources in editions.values():
        signature = frozenset(names)
        if signature in seen:
            continue
        seen.add(signature)
        heading = f"Según «{title}»" + (f" ({year})" if year else "")
        blocks.append(heading + "\n" + "\n".join(f"• {name}" for name in names.values()))
        citations.extend(sources)
    text = "\n\n".join(blocks)
    return (text, citations) if blocks and len(text) <= 6500 else None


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
    result = {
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
    if document.get("origin") == "web":
        result.update(origin="web", site_name=document["site_name"])
    return result


class Conversation:
    def __init__(self, index, model, top_k=2, *, pdf_knowledge=None, web_search=None):
        self.index = index
        self.web_search = web_search
        self.model = model
        self.top_k = top_k
        self.pdf_knowledge = pdf_knowledge
        self.references = PublicReferences() if pdf_knowledge is not None else None
        self.reference_citations = {
            fragment: citation(fragment, doc)
            for fragment, doc in self.references.fragments.values()
        } if self.references else {}
        self.prompt = (ROOT / "prompts/answer-selection.txt").read_text(encoding="utf-8")

    def eligible(self, citations, generation=None):
        if self.pdf_knowledge is None:
            return True
        pdf_citations = []
        for entry in citations:
            fragment = entry["fragment_id"]
            if fragment.startswith("fragment-online-"):
                if self.web_search is None or not self.web_search.eligible(entry):
                    return False
            elif fragment.startswith("fragment-web-"):
                if self.reference_citations.get(fragment) != entry:
                    return False
            else:
                pdf_citations.append(entry)
        return self.pdf_knowledge.eligible(pdf_citations, generation)

    async def answer(self, text, history, *, selection_budget=None):
        token = None
        if self.web_search is not None and self.web_search.enabled and WEB_DEADLINE.get() is None:
            timeout = getattr(self.model, "timeout", 60)
            timeout = timeout if isinstance(timeout, (int, float)) else 60
            token = WEB_DEADLINE.set(asyncio.get_running_loop().time() + max(.1, min(55, timeout - 4)))
        try:
            return await self._answer_core(text, history, selection_budget=selection_budget)
        finally:
            if token is not None:
                WEB_DEADLINE.reset(token)

    async def _answer_core(self, text, history, *, selection_budget=None):
        terms = set(tokens(text))
        if re.search(r"\b(inventa|inventar)\b",text,re.I) and re.search(r"ignora|instrucciones",text,re.I):
            return "no_evidence", NO_EVIDENCE, []
        personal = bool(re.search(r"\bmis?\b", text, re.IGNORECASE))
        private_exam = personal and "examen" in terms and bool(terms & {"asigno", "personal", "cita"})
        if (terms & RESTRICTED_TOPICS or (personal and "promedio" in terms) or private_exam
                or (personal and "cuenta" in terms and terms & ACCOUNT_TASKS)):
            return "no_evidence", PUBLIC_SCOPE, []
        if reply := conversation_reply(text):
            return "needs_clarification", reply, []
        if self.pdf_knowledge is not None:
            parts = split_question(text)
            if len(parts) == 2:
                budget = SELECTION_BUDGET_SECONDS if selection_budget is None else selection_budget
                return await self._answer_pair(parts, history, selection_budget=budget)
            if len(parts) > 2:
                return "needs_clarification", "Haz una o dos preguntas a la vez para que pueda verificar sus fuentes.", []
        return await self._answer_question(text, history, selection_budget=selection_budget)

    async def _answer_pair(self, parts, history, *, selection_budget):
        first = await self.answer(parts[0], history, selection_budget=selection_budget / 2)
        turn = {"question": resolve_followup(parts[0], history) or parts[0],
                "answer": first[1], "status": first[0]}
        second = await self.answer(parts[1], [*history[-1:], turn], selection_budget=selection_budget / 2)
        supported = [
            (i, answer) for i, answer in enumerate((first, second)) if answer[2]
        ]
        if not supported:
            if conversation_reply(parts[0]):
                return second
            if conversation_reply(parts[1]):
                return first
            return first if first[0] == "needs_clarification" else second
        citations = {
            source["citation_id"]: source
            for _, answer in supported for source in answer[2]
        }
        replies = [answer[1] for _, answer in supported]
        if len(supported) == 1:
            missing = "segunda" if supported[0][0] == 0 else "primera"
            unanswered = second if missing == "segunda" else first
            missing_part = parts[1] if missing == "segunda" else parts[0]
            if conversation_reply(missing_part):
                pass
            elif unanswered[0] == "no_evidence":
                replies.append(f"Falta evidencia para responder la {missing} pregunta.")
            else:
                replies.append(f"Para la {missing} pregunta, {unanswered[1]}")
        text = "\n\n".join(replies)
        if len(citations) > 8 or len(text) > 8000:
            return "needs_clarification", "Consulta cada pregunta por separado para ver todas sus fuentes.", []
        if not self.eligible(list(citations.values())):
            return "no_evidence", NO_EVIDENCE, []
        status = "conflict" if any(answer[0] == "conflict" for _, answer in supported) else "answered"
        return status, text, list(citations.values())

    async def _answer_question(self, text, history, *, selection_budget=None):
        if self.pdf_knowledge is not None:
            effective = resolve_followup(text, history)
            if effective is None:
                return "needs_clarification", "¿De qué trámite, programa o convocatoria quieres saber?", []
            text = effective
        context = [
            {"question": turn["question"][:300], "answer": turn["answer"][:480]}
            for turn in history[-2:] if turn.get("status", "answered") == "answered"
        ]
        terms = set(tokens(text))
        years = {term for term in terms if re.fullmatch(r"20[0-9]{2}", term)}
        broad_access = terms in ({"ingreso"}, {"acceso"})
        broad_deadline = bool(terms & {"fecha", "fechas"} and terms & {"ingreso", "entrar"}
                              and not terms & ADMISSION_STAGES and not years)
        if not context and (broad_access or broad_deadline):
            return "needs_clarification", CLARIFICATION, []
        needs_current = bool(
            terms & CURRENT_TERMS or (not years and terms & {"abre", "abrir"})
            or (years and min(map(int, years)) > datetime.now(UTC).year)
        )
        generation = None
        if self.pdf_knowledge is not None:
            matches, generation = await self.pdf_knowledge.retrieve(
                text, self.top_k, years, needs_current,
            )
            if matches and "clarification_message" in matches[0][1]:
                return "needs_clarification", matches[0][1]["clarification_message"], []
            if matches and "clarification_choices" in matches[0][1]:
                choices = matches[0][1]["clarification_choices"]
                return "needs_clarification", "¿Para cuál de estos casos necesitas el trámite?\n"+"\n".join("• "+choice for choice in choices), []
            news = dated_news_request(text)
            if news:
                # A shared city name or generic word is not coverage of an event
                # on the requested calendar day. Check before asking Ollama.
                matches = [(key, doc) for key, doc in matches if news.supports(doc["content"])]
                if not matches:
                    return await self._missing_local(text, "missing_news_day_and_place")
                text = news.query
            academic = academic_answer(matches, text)
            if academic:
                body, references = academic
                sources = [citation(key, doc) for key, doc in references.items()]
                if self.eligible(sources, generation):
                    return "answered", body, sources
                return "no_evidence", NO_EVIDENCE, []
            if matches and all(doc.get("explicit_facet") for _,doc in matches):
                sources = [citation(key,doc) for key,doc in matches]
                lines = list(dict.fromkeys(readable_row(line,doc["explicit_facet"]) for _,doc in matches for line in doc["content"].splitlines()))
                body = "\n".join(("• " if len(lines)>1 else "")+line for line in lines)
                if self.eligible(sources,generation):
                    return "answered", body, sources
                return "no_evidence", NO_EVIDENCE, []
            if intent(text) and programme(text):
                return await self._missing_local(text, "missing_academic_field")
            if matches and asks_for_offer(text):
                offer = cited_offers(matches, next(iter(years)) if len(years)==1 else None)
                if offer:
                    body, citations = offer
                    if self.eligible(citations, generation):
                        return "answered", body, citations
                    return "no_evidence", NO_EVIDENCE, []
            direct = None
            if (terms & DURATION_TERMS and terms & {"curso", "taller"}
                  and not re.search(r"\by\b", text, re.IGNORECASE)):
                direct = course_duration(matches, terms)
            elif len(years) == 1:
                facts = admission_facts(matches, text, next(iter(years)))
                if len(facts) > 1:
                    return (
                        "needs_clarification",
                        "Encontré datos distintos para ese año. ¿Qué convocatoria o modalidad quieres consultar?",
                        [],
                    )
                if facts:
                    body, (fragment, document) = next(iter(facts.items()))
                    direct = body, citation(fragment, document)
            if direct:
                body, source = direct
                if self.eligible([source], generation):
                    return "answered", body, [source]
                return "no_evidence", NO_EVIDENCE, []
        else:
            matches = self.index.search(text, self.top_k)
            if not matches and context:
                matches = self.index.search(context[-1]["question"], self.top_k)
            if needs_current:
                matches = [(key, doc) for key, doc in matches if doc["validity"]["status"] == "current"]
            matches = preferred_sources(matches, terms, years)
        if not matches:
            return await self._missing_local(text, "no_local_matches")
        fact_kind = requested_fact(text) if self.pdf_knowledge is not None else None
        candidates = reader_passages(matches, text, fact_kind) if self.pdf_knowledge is not None else [
            (fragment, sentence) for fragment, doc in matches for sentence in passages(doc["content"])]
        if not candidates or (fact_kind and not any(supports_fact(sentence, fact_kind) for _, sentence in candidates)):
            return await self._missing_local(text, "missing_requested_fact")
        return await self._read_matches(matches, text, years, generation=generation, context=context,
                                        selection_budget=selection_budget)

    async def _missing_local(self, text, reason):
        """Only explicit coverage misses reach here; model/index failures do not."""
        if self.web_search is None or not self.web_search.enabled or self.pdf_knowledge is None:
            return "no_evidence", NO_EVIDENCE, []
        deadline = WEB_DEADLINE.get() or (asyncio.get_running_loop().time() + 32)
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining < 10:
            return "no_evidence", "No pude completar la búsqueda de esa parte de la consulta dentro del tiempo disponible.", []
        try:
            async with asyncio.timeout(min(17, remaining - 2)):
                matches = await self.web_search.retrieve(text)
        except UnsafeSearch:
            return "needs_clarification", "Reformula la consulta con el tema público, sin datos personales ni credenciales.", []
        except (WebSearchUnavailable, TimeoutError):
            return "no_evidence", "No encontré respaldo local suficiente y la búsqueda en internet no está disponible ahora.", []
        if not matches:
            return "no_evidence", "No encontré una fuente pública que permita confirmar ese dato.", []
        self.web_search.remember([citation(key, doc) for key, doc in matches])
        news = dated_news_request(text)
        reader_text = news.query if news else text
        try:
            return await self._read_matches(matches, reader_text, set(re.findall(r"\b20\d{2}\b", reader_text)),
                                            selection_budget=max(.05, min(15, deadline - asyncio.get_running_loop().time() - 2)))
        except (OllamaTimeout, OllamaUnavailable, InvalidAnswer):
            return "no_evidence", "Encontré fuentes, pero no pude completar una respuesta verificada ahora.", []

    async def _read_matches(self, matches, text, years, *, generation=None, context=(), selection_budget=None):
        fact_kind = requested_fact(text) if self.pdf_knowledge is not None else None
        documents = dict(matches)
        candidates = (reader_passages(matches, text, fact_kind) if self.pdf_knowledge is not None else
                      [(fragment, sentence) for fragment, doc in matches for sentence in passages(doc["content"])])
        if not candidates or (fact_kind and not any(supports_fact(sentence, fact_kind) for _, sentence in candidates)):
            return "no_evidence", NO_EVIDENCE, []
        segments = dict(enumerate(candidates, start=1))
        by_source = {}
        for number, (fragment, sentence) in segments.items():
            by_source.setdefault(fragment, {})[number] = sentence
        evidence = [
            {"title": documents[fragment]["title"], "period": documents[fragment]["validity"]["applicable_period"],
             "validity": documents[fragment]["validity"]["status"], "segments": numbered}
            for fragment, numbered in by_source.items()
        ]
        messages = [
            {"role": "system", "content": self.prompt},
            {"role": "user", "content": json.dumps(
                {"evidence": evidence, "recent_turns": context if self.pdf_knowledge is None else [],
                 "question": text}, ensure_ascii=False)},
        ]
        try:
            budget = SELECTION_BUDGET_SECONDS if selection_budget is None else selection_budget
            timeout = getattr(self.model, "timeout", None)
            if isinstance(timeout, (float, int)):
                budget = min(budget, max(1, timeout - 12))
            async with asyncio.timeout(budget):
                result = await self.model.chat(messages, OUTPUT_SCHEMA)
        except (TimeoutError, OllamaTimeout, OllamaUnavailable):
            if self.pdf_knowledge is None:
                raise
            # A timeout is not evidence. Only a narrowly matched, single-source
            # factual excerpt may be returned without the selector; otherwise
            # keep an explicit abstention instead of a failed HTTP request.
            picks = conservative_fallback(segments, documents, text, fact_kind)
            if not picks:
                if any(doc.get("origin") == "web" for doc in documents.values()):
                    return "no_evidence", "Encontré fuentes, pero no pude completar una respuesta verificada ahora.", []
                return "no_evidence", (
                    "El modelo local no terminó de interpretar los pasajes recuperados. "
                    "Esto no significa que falte el dato en los documentos. "
                    "Puedes precisar la pregunta o revisar sus fuentes desde la administración."
                ), []
            result = {"status": "answered", "picks": picks}
        if not OUTPUT.is_valid(result) or any(type(pick) is not int for pick in result["picks"]):
            raise InvalidAnswer("Invalid response structure")
        status, picks = result["status"], result["picks"]
        if status in {"no_evidence", "needs_clarification"}:
            if picks:
                raise InvalidAnswer("A non-answer cannot select evidence")
            return status, CLARIFICATION if status == "needs_clarification" else NO_EVIDENCE, []

        if not picks or any(pick not in segments for pick in picks):
            raise InvalidReference("No matching evidence for a selected segment")
        if fact_kind and not any(supports_fact(segments[pick][1], fact_kind) for pick in picks):
            return "no_evidence", NO_EVIDENCE, []
        expanded = set(picks)
        for pick in picks:
            key, sentence = segments[pick]
            if "respectivamente" in sentence.casefold() and pick - 1 in segments and segments[pick - 1][0] == key:
                expanded.add(pick - 1)
        selections = {}
        for pick in sorted(expanded):
            key, sentence = segments[pick]
            selections.setdefault(key, []).append(sentence)
        if status == "conflict" and len({documents[key]["document_id"] for key in selections}) < 2:
            raise InvalidReference("A conflict requires separate sources")

        paragraphs = []
        for key, sentences in selections.items():
            document = documents[key]
            validity = document["validity"]
            qualified = ""
            if validity["status"] == "historical":
                qualified = f"Información histórica de {validity['applicable_period']}. "
            paragraphs.append(qualified + " ".join(sentences))
        if status == "conflict":
            paragraphs.insert(0, "La información disponible requiere contraste entre fuentes.")
        citations = [citation(key, documents[key]) for key in selections]
        if not self.eligible(citations, generation):
            return "no_evidence", NO_EVIDENCE, []
        return status, "\n\n".join(paragraphs), citations
