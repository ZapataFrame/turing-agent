"""Adapt published local PDF passages to the existing conversation contract."""

import asyncio
import re
from datetime import datetime
from urllib.parse import urlsplit

from .academic_queries import programme, intent, plain
from .answer_facts import admission_facts, requested_fact, supports_fact
from .query_plan import select_explicit_rows, plan_question, conditional_procedure
from ingestion.text import tokens
from ingestion.pdf_rag_ingest import OllamaEmbedder
from ingestion.pdf_rag_store import Store

PASSAGE_BUDGET = 3200
DATED_PASSAGE_BUDGET = 6500
NEIGHBOR_BUDGET = 1600
WINDOW_TERMS = frozenset(
    "costo costos cuesta cuando duracion fecha fechas horario horarios importe pago precio requisitos".split()
)
QUERY_FILLER = frozenset(
    "actual actuales actualmente ahora aparece aparecen ayuda busca buscar cuales cuantas cuanto cuantos dame "
    "datos decirme dime encuentra exacta exacto explica favor hoy incluye incluyen indica indican informacion lista "
    "menciona mencionan mencioname muestra muestrame nombres ofrece ofrecen podrias presenta presentan puedes saber "
    "tiene tienen upv upvictoria "
    "universidad politecnica victoria quisiera quiero hay puedo vigente vigentes".split()
)
QUERY_QUALIFIERS = frozenset(
    "consulta convocatoria costo costos cuesta cuestan cuota fecha fechas pasos precio precios "
    "proceso procesos publica publicacion requisitos tramite tramites".split()
)
OFFER_PHRASES = ("oferta educativa", "oferta académica", "programas educativos", "programas académicos",
                 "programa educativo", "programa académico")
OFFER_TERMS = frozenset({"carrera", "carreras", "estudiar", "oferta", "ofertas"})
OFFER_LEVEL_WORDS = frozenset({
    "tsu", "tsus", "tecnico", "superior", "universitario",
    "ingenieria", "ingenierias", "licenciatura", "licenciaturas",
    "posgrado", "posgrados", "maestria", "maestrias", "doctorado", "doctorados",
    "nivel", "niveles",
})
OFFER_FORMAT_WORDS = frozenset({
    "academica", "academicas", "academico", "academicos", "agrupada", "agrupadas", "agrupado",
    "agrupados", "categoria", "categorias", "consulta", "consultar",
    "cuenta", "cuentan", "disponible", "disponibles", "educativa", "educativas",
    "educativo", "educativos", "en", "existe", "existen", "formato", "guiones", "linea", "lineas",
    "listado", "orden", "ordenado", "ordenadas", "puntos", "salto", "saltos", "seccion", "seccionado",
    "seccionada", "seccionadas", "secciones", "separa", "separalas", "separados",
    "separadas", "si", "todas", "todos", "ver", "vinetas",
})
OFFER_DISQUALIFIERS = frozenset({
    "asignatura", "asignaturas", "beca", "becas", "calendario", "carga", "cargas",
    "cedula", "contacto", "correo", "costo", "costos", "cuando", "cuesta", "cuota",
    "cuotas", "donde", "docente", "docentes", "duracion", "egreso", "estadia", "fecha",
    "fechas", "horario", "horarios", "importe", "inscripcion", "materia", "materias",
    "pago", "pasos", "plan", "precio", "precios", "proceso", "profesor", "profesora",
    "profesores", "reinscripcion", "requisito", "requisitos", "servicio", "telefono",
    "titulacion", "titulo", "tramite", "tramites",
})
OFFER_KEYWORDS = OFFER_TERMS | frozenset(tokens(" ".join(OFFER_PHRASES)) + [
    "admision", "ciclo", "convocatoria", "estudio", "estudios", "ingreso", "nuevo", "opciones", "periodo",
])
PROGRAM_PREFIXES = frozenset({"ingenieria", "licenciatura", "maestria", "doctorado", "tsu"})
INLINE_POSTGRAD_RE = re.compile(
    r"\b((?:Maestría|Doctorado)\s+en\s+[A-ZÁÉÍÓÚÑ][A-Za-zÁÉÍÓÚÑáéíóúñ\s]{3,80}?)"
    r"(?=[.,;()]|\s+(?:en\s+https?://|y\s+cuenta|con\s+|para\s+))"
)
FACULTY_KEYWORDS = frozenset({"docente", "docentes", "profesor", "profesora", "profesores", "profesoras"})
FACULTY_PHRASES = ("directorio", "plantilla docente", "personal docente", "personal académico")


def _question_keywords(question):
    return {word for word in tokens(question) if word not in QUERY_FILLER and not word.isdecimal()}


def asks_for_offer(question):
    if programme(question):
        return False
    keywords = _question_keywords(question)
    if not keywords or (keywords & OFFER_DISQUALIFIERS):
        return False
    if not keywords <= (OFFER_KEYWORDS | OFFER_LEVEL_WORDS | OFFER_FORMAT_WORDS):
        return False
    academic_programs = (keywords & {"programa", "programas"} and
                         keywords & {"academico", "academicos", "educativo", "educativos", "estudio", "estudios"})
    level_listing = bool(keywords & {"tsu", "tsus", "posgrado", "posgrados", "maestria", "maestrias", "doctorado", "doctorados"})
    return bool(keywords & OFFER_TERMS or academic_programs or level_listing)


def _is_program_line(words):
    if not (2 <= len(words) <= 26):
        return False
    if words[0] in PROGRAM_PREFIXES:
        return True
    return len(words) >= 4 and tuple(words[:3]) == ("tecnico", "superior", "universitario")


def offer_programs(text):
    programs = {}
    for raw_line in text.splitlines():
        candidates = [raw_line]
        if "|" in raw_line:
            parts = [part.strip() for part in raw_line.split("|") if part.strip()]
            if len(parts) >= 2 and any(label in plain(parts[0]) for label in ("nombre oficial", "titulacion intermedia", "programa")):
                candidates.append(parts[1])
        for candidate in candidates:
            name = candidate.lstrip(" •●▪*–-\t").strip()
            words = tokens(name)
            if _is_program_line(words):
                programs.setdefault(tuple(words), name)
        for match in INLINE_POSTGRAD_RE.finditer(raw_line):
            name = match.group(1).strip()
            words = tokens(name)
            if _is_program_line(words):
                programs.setdefault(tuple(words), name)
    return list(programs.values())


def _offer_priority(passage, metadata):
    title_words = tokens(metadata.get("title", ""))
    title = " ".join(title_words)
    section = " ".join(tokens(passage["section"]))
    body = " ".join(tokens(passage["text"]))
    catalog = any(label in f"{title} {section}" for label in ("oferta educativa", "oferta academica"))
    intake_title = "nuevo ingreso" in title or (
        "convocatoria" in title_words and bool({"ingreso", "admision"}.intersection(title_words))
    )
    intake = (intake_title and
              any(label in body for label in ("programas educativos", "programas academicos")))
    if not (catalog or intake):
        return None

    program_count = len(offer_programs(passage["text"]))
    if program_count < 2:
        return None
    years = re.findall(r"\b(?:19|20)\d{2}\b", metadata.get("period") or "")
    return catalog, max(years, default=""), program_count


def _faculty_priority(passage, metadata):
    heading = " ".join(tokens(f"{metadata.get('title', '')} {passage['section']}"))
    if any(" ".join(tokens(phrase)) in heading for phrase in FACULTY_PHRASES):
        overlap = FACULTY_KEYWORDS.intersection(tokens(passage["text"]))
        if overlap:
            return (len(overlap),)
    return None


class RetrievalUnavailable(RuntimeError):
    """The active catalogue cannot be searched with its embedding model."""


class PdfKnowledge:
    def __init__(self, root, ollama_url):
        self.store = Store(root)
        self.ollama_url = ollama_url
        self._passages_cache = None
        self._embedder = None
        self._embedder_key = None
        self._scope_cache = None

    async def scope_hint(self, question):
        return await asyncio.to_thread(self._scope_hint, question)

    def _scope_hint(self, question):
        """Resolve published names, not visitor identities, from the active corpus."""
        generation = self.store.current_generation()
        if self._scope_cache is None or self._scope_cache[0] != generation:
            result = self.store.document_passages(lambda metadata: True)
            people, subjects = set(), set()
            for hit in result["hits"]:
                for line in hit["text"].splitlines():
                    person = re.search(r"(?:Docente|Profesor(?:a)?|Nombre del docente)\s*:\s*([^|\n;]+)", line, re.I)
                    if person:
                        people.add(person[1].strip())
                    subject = re.search(r"Asignatura\s*/\s*Componente\s*:\s*([^|\n]+)", line, re.I)
                    if subject:
                        subjects.add(subject[1].strip())
            self._scope_cache = (result["generation"], people, subjects)
        words = set(tokens(question))
        ignored = {"dr", "dra", "mtro", "mtra", "lic", "ing", "docente", "profesor", "profesora"}
        people = [name for name in self._scope_cache[1] if len((set(tokens(name)) - ignored) & words) >= 2]
        subjects = [name for name in self._scope_cache[2] if set(tokens(name)) and set(tokens(name)) <= words]
        if subjects:
            longest = max(len(tokens(name)) for name in subjects)
            subjects = [name for name in subjects if len(tokens(name)) == longest]
        return {**({"person": people[0]} if len(people) == 1 else {}),
                **({"subject": subjects[0]} if len(subjects) == 1 else {})}

    def ready(self):
        return self.store.active_model() is not None

    def composition_context(self, citations):
        """Only registered metadata from the cited active versions may contextualize prose."""
        titles = {c['title'] for c in citations}
        wanted = {(c['document_id'], c['document_version']) for c in citations}
        context = {}
        for hit in self.store.document_passages(lambda md: md.get('title') in titles)['hits']:
            _, doc = as_evidence(hit)
            if (doc['document_id'], doc['version']) in wanted:
                context[doc['document_id']] = {'title': doc['title'], 'period': doc['validity']['applicable_period']}
        return list(context.values())

    async def retrieve(self, question, limit, years, needs_current):
        return await asyncio.to_thread(self._retrieve, question, limit, years, needs_current)

    def _retrieve(self, question, limit, years, needs_current):
        name, kind = programme(question), intent(question)
        from .answer_policy import requested_field, covers
        field = requested_field(question)
        from .procedures import resolve, named, intent as procedure_intent
        if procedure_intent(question) and named(question):
            snapshot = self.store.document_passages(lambda md: True, tuple(sorted(years)) or None, needs_current)
            guide = resolve(snapshot['hits'], question)
            if guide:
                if 'clarification_message' in guide:
                    return [('procedure-clarification', guide)], snapshot['generation']
                return [('procedure-guide', {'procedure_guide': guide})], snapshot['generation']
        if name and field == "programme_overview":
            result = self.store.document_passages(
                lambda md: programme(md.get('title', '')) == name
                and not re.search(r'plan de estudios|programas de asignatura', plain(md.get('title', ''))),
                tuple(sorted(years)) or None, needs_current)
            chosen, descriptions = [], []
            for hit in result['hits']:
                # References and individual curriculum rows do not explain the degree.
                if re.search(r'referencias|fuentes|metadatos', plain(hit['section'])):
                    continue
                lines = [line for line in hit['text'].splitlines() if covers(question, line, hit['title'])
                         and not re.match(r'\s*vision\s*:', plain(line))]
                if lines:
                    key, doc = as_evidence(hit)
                    chosen.append((key, doc | {'content': '\n'.join(lines)}))
                    direct = [line for line in lines if re.search(
                        r'^objetivo del plan de estudios\s*:|\begresado\b.*\b(?:profesional|competente)\b', plain(line))]
                    if direct:
                        descriptions.append((key, doc | {'content': '\n'.join(direct), 'explicit_facet': 'programme_overview'}))
            return (descriptions or chosen)[:8], result['generation']
        person = self._scope_hint(question).get("person")
        if person:
            ignored = {"dr", "dra", "mtro", "mtra", "lic", "ing"}
            person_words = set(tokens(person)) - ignored
            result = self.store.document_passages(lambda metadata: True, tuple(sorted(years)) or None, needs_current)
            matches = []
            for hit in result["hits"]:
                rows = [line for line in hit["text"].splitlines()
                        if person_words <= set(tokens(line)) and re.search(r"\bDocente\s*:", line, re.I)]
                if rows:
                    fragment, document = as_evidence(hit)
                    matches.append((fragment, document | {"content": "\n".join(rows),
                        **({"explicit_facet": "faculty_profile"} if field in {None, "education", "contact", "education_institution"} else {})}))
            if matches:
                return matches[:8], result["generation"]
        if field in {"credits", "course_content"}:
            subject = self._scope_hint(question).get("subject")
            if not subject:
                from .answer_policy import meaningful
                topic = meaningful(question) - set('credito creditos materia materias asignatura asignaturas temario contenido contenidos cuantos cuantas que en la el los las del de y veremos ver tiene'.split())
                choices = sorted(value for value in self._scope_cache[2] if topic and topic <= set(tokens(value)))
                if choices:
                    message = '¿Te refieres a ' + ', '.join(choices[:4]) + '? Indica la carrera o versión del plan de estudios.'
                    return [('clarify-subject', {'clarification_message': message})], self.store.current_generation()
            if subject:
                result = self.store.document_passages(
                    lambda metadata: not name or programme(metadata.get("title", "")) == name,
                    tuple(sorted(years)) or None, needs_current)
                chosen = []
                all_subjects = self._scope_cache[2]
                for hit in result["hits"]:
                    rows = []
                    active = plain(subject) in plain(hit["section"])
                    for line in hit["text"].splitlines():
                        row = re.match(r"Asignatura\s*/\s*Componente\s*:\s*([^|]+)", line, re.I)
                        if row:
                            if plain(row[1].strip()) == plain(subject) and field == "credits" and covers(question, line):
                                rows.append(line)
                            active = plain(row[1].strip()) == plain(subject)
                            continue
                        heading = line.strip().lstrip("0123456789. ")
                        if plain(heading) in {plain(value) for value in all_subjects}:
                            active = plain(heading) == plain(subject)
                        if field == "course_content" and active:
                            rows.append(line)
                    body = "\n".join(rows)
                    if body and covers(question, body, hit["title"]):
                        fragment, doc = as_evidence(hit)
                        chosen.append((fragment, doc | {"content": subject + ":\n" + body,
                                                      "explicit_facet": "curriculum"}))
                signatures = {doc["content"] for _, doc in chosen}
                credits = {value for _, doc in chosen for value in
                           re.findall(r"Créditos?\s*:\s*([\d.,]+)", doc["content"], re.I)}
                versions = {(doc["document_id"], doc["version"]) for _, doc in chosen}
                if (field == "credits" and len(credits) > 1 or
                        field == "course_content" and len(versions) > 1 and len(signatures) > 1):
                    return [("clarify-subject", {"clarification_message": "¿De qué carrera o versión del plan de estudios quieres consultar esa materia?"})], result["generation"]
                return chosen[:8], result["generation"]
        if name and kind:
            def selected(metadata):
                title = metadata.get("title", "")
                if programme(title) != name:
                    return False
                plan = "plan de estudios" in plain(title)
                return (not plan and "programas de asignatura" not in plain(title)) if kind == "duration" else plan
            result = self.store.document_passages(selected, tuple(sorted(years)) or None, needs_current)
            return [as_evidence(hit) for hit in result["hits"]], result["generation"]
        words = set(tokens(question))
        statements = words & {"mision", "vision"}
        if statements and not name and words <= set(
            "explica explicame dime cual cuales es son la el de del y mision vision institucional "
            "institucion universidad politecnica victoria upv que tiene su sabes sobre por favor".split()
        ):
            result = self.store.document_passages(
                lambda metadata: "institucional" in tokens(metadata.get("title", "")),
                tuple(sorted(years)) or None, needs_current)
            matches = []
            for hit in result["hits"]:
                lines = [line.strip(" •–-") for line in hit["text"].splitlines()]
                body = [line for line in lines if ":" in line and set(tokens(line.split(":", 1)[0])) & statements
                        and len(line.split(":", 1)[1].strip()) > 20]
                if body:
                    fragment, document = as_evidence(hit)
                    matches.append((fragment, document | {"content": "\n".join(body), "explicit_facet": "institutional_statement"}))
            return matches, result["generation"]
        fact_kind = requested_fact(question)
        if len(years) == 1 and fact_kind == "date":
            result = self.store.document_passages(lambda metadata: True, tuple(sorted(years)), needs_current)
            facts = admission_facts([as_evidence(hit) for hit in result["hits"]], question, next(iter(years)))
            if facts:
                # An explicit event year takes precedence over semantic similarity
                # to another intake in the same multi-year document.
                return list(dict(facts.values()).items()), result["generation"]
        plan = plan_question(question)
        if plan.facet:
            generation = self.store.current_generation()
            if self._passages_cache is None or self._passages_cache["generation"] != generation:
                self._passages_cache = self.store.document_passages(lambda metadata: True)
            hits = self._passages_cache["hits"]
            # Filter with the same source period rules as ordinary retrieval.
            from ingestion.pdf_rag_store import _period_ok
            hits = [h for h in hits if _period_ok(h["metadata"], tuple(sorted(years)) or None, needs_current)]
            choices = conditional_procedure(hits,question)
            if choices:
                # This message asks for the missing user context; it asserts no university facts.
                return [("clarify-procedure", {"clarification_choices":choices})], self._passages_cache["generation"]
            selection = select_explicit_rows(hits,question)
            if selection is not None:
                selected, selected_plan = selection
                if selected_plan.facet == 'need_narrow':
                    return [("clarify-size", {"clarification_message":"La lista es extensa. ¿Qué trámite o etapa necesitas para mostrar la información completa?"})], self._passages_cache["generation"]
                if selected_plan.facet == 'ambiguous_price':
                    return [("clarify-price", {"clarification_message":"Encontré importes distintos. ¿Qué convocatoria, modalidad o nivel necesitas consultar?"})], self._passages_cache["generation"]
                return [(fragment, document | {"content":body, "explicit_facet":plan.facet})
                        for hit,body in selected for fragment,document in [as_evidence(hit)]], self._passages_cache["generation"]
        if needs_current and not self.store.document_passages(lambda metadata: True, current=True)["hits"]:
            return [], self.store.current_generation()
        keywords = _question_keywords(question)
        filters = {"limit": min(limit, 5), "period": tuple(sorted(years)) or None, "current": needs_current}
        if not keywords:
            return [], self.store.current_generation()
        if asks_for_offer(question):
            filters["limit"] = min(limit, 3) if years else 1
            result = self.store.search(question, mode="lexical", keywords=OFFER_PHRASES,
                                       passage_priority=_offer_priority, one_per_version=True,
                                       neighbor_filter=_offer_neighbor, **filters)
            postgrad_requested = bool(keywords & {"posgrado", "posgrados", "maestria", "maestrias", "doctorado", "doctorados"})
            if postgrad_requested or not years:
                postgrad = self.store.document_passages(
                    lambda metadata: bool(set(tokens(metadata.get("title", ""))) & {"maestria", "doctorado"}),
                    tuple(sorted(years)) or None, needs_current,
                )
                seen_versions = {hit["version_id"] for hit in result["hits"]}
                for hit in postgrad["hits"]:
                    if hit["version_id"] not in seen_versions and hit["page_start"] == 1 and offer_programs(hit["text"]):
                        result["hits"].append(hit)
                        seen_versions.add(hit["version_id"])
        elif keywords <= FACULTY_KEYWORDS:
            result = self.store.search(question, mode="lexical", keywords=FACULTY_PHRASES,
                                       passage_priority=_faculty_priority, **filters)
        else:
            result = self._search_hybrid(question, keywords, filters, fact_kind)
        matches = []
        remaining = DATED_PASSAGE_BUDGET if years else PASSAGE_BUDGET
        window_remaining = NEIGHBOR_BUDGET
        anchors = set()
        for hit in result["hits"]:
            size = len(hit["text"])
            if anchor := hit.get("neighbor_of"):
                if anchor not in anchors or size > window_remaining:
                    continue
                window_remaining -= size
            else:
                if size > remaining:
                    continue
                anchors.add(hit["chunk_id"])
                remaining -= size
            fragment, document = as_evidence(hit)
            matches.append((fragment, document))
        return matches, result["generation"]

    def _search_hybrid(self, question, keywords, filters, fact_kind):
        topics = keywords - QUERY_QUALIFIERS or keywords

        def priority(passage, _):
            # search_text also contains injected title and period, so only count the actual passage.
            words = set(tokens(passage["text"]))
            if not topics & words:
                return None
            return (bool(fact_kind and supports_fact(passage["text"], fact_kind)),)

        def neighbor_filter(anchor, neighbor):
            shared_section = bool(anchor["section"] and anchor["section"] == neighbor["section"])
            return shared_section or bool(topics & set(tokens(neighbor["text"])))

        try:
            model = self.store.active_model()
            if model is None:
                return self.store.search(question, **filters)
            key = (self.ollama_url, model["name"], model.get("digest"), model.get("dimension"))
            embedder = self._embedder if self._embedder_key == key else None
            if embedder is None:
                embedder = OllamaEmbedder(self.ollama_url, model["name"], dimension=model["dimension"],
                                          attempts=1)
                if embedder.model != model:
                    raise RetrievalUnavailable("Embedding model differs from the active PDF index")
                self._embedder = embedder
                self._embedder_key = key
            else:
                embedder.verify_model()
            vector = embedder.query(question)
            return self.store.search(
                question, vector=vector, model=model, keywords=None if filters["period"] else keywords,
                passage_priority=priority,
                neighbor_filter=neighbor_filter if keywords & WINDOW_TERMS else None,
                **filters,
            )
        except (OSError, ValueError) as exc:
            self._embedder = None
            self._embedder_key = None
            raise RetrievalUnavailable("PDF hybrid retrieval unavailable") from exc

    def eligible(self, citations, generation=None):
        if not citations:
            return True
        versions = []
        for entry in citations:
            match = re.fullmatch(r"fragment-pdf-([0-9]+)-[0-9]+", entry["fragment_id"])
            if match is None:
                return False
            versions.append(int(match.group(1)))
        return self.store.eligible(versions, generation)


def _offer_neighbor(anchor, neighbor):
    return bool(anchor["section"] and anchor["section"] == neighbor["section"]
                and offer_programs(neighbor["text"]))


def as_evidence(hit):
    metadata = hit["metadata"]
    fragment = f"fragment-pdf-{hit['version_id']}-{hit['chunk_id']}"
    pages = str(hit["page_start"])
    if hit["page_start"] != hit["page_end"]:
        pages = f"{pages}–{hit['page_end']}"
    location = f"PDF, página {pages}"
    if hit["section"]:
        location += f" · {hit['section']}"
    return fragment, {
        "document_id": f"pdf-source-{hit.get('source_id', hit['version_id'])}",
        "version": hit["sha256"],
        "title": hit["title"],
        "publisher": metadata["publisher"],
        "source_type": metadata["source_type"],
        "source_url": urlsplit(hit["source_url"])._replace(fragment=f"page={hit['page_start']}").geturl(),
        "retrieved_at": datetime.fromisoformat(metadata["retrieved_at"]).isoformat(),
        "published_at": metadata.get("published_at") or None,
        "provenance": {"source_location": location[:500]},
        "validity": {
            "status": metadata.get("validity") or "unknown",
            "applicable_period": metadata.get("period") or None,
        },
        "content": hit["text"],
    }
