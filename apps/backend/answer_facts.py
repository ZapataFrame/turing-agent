"""Check answer types and read explicit facts from admission documents."""

import re

from ingestion.text import tokens

from .query_context import normalized

MONTH = r"(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)"
DAY_MONTH = rf"\d{{1,2}} de {MONTH}"
DATE = re.compile(rf"\b{DAY_MONTH}\b|\b\d{{1,2}}[/.-]\d{{1,2}}[/.-](?:20)?\d{{2}}\b")
MONEY = re.compile(r"\$\s*\d[\d.,]*|\b\d[\d.,]*\s*(?:pesos|mxn)\b|\b(?:gratuit[oa]|sin costo)\b")
DURATION = re.compile(r"\b(?:\d+(?:[.,]\d+)?|un[ao]?|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)"
                      r"\s+(?:horas?|dias?|semanas?|mes(?:es)?|anos?)\b")
RESULT_DATE = re.compile(rf"\b(?:publicacion de resultados|resultados[^\n]{{0,80}}?\bestaran disponibles)"
                         rf"[^\n]{{0,120}}?\b({DAY_MONTH}(?: de)? 20\d{{2}})\b")
REGISTRATION_RANGE = re.compile(rf"\b(?:solicitud de examen de ad(?:-\s*)?mision|registro de aspirantes)"
                                rf"[^\n]{{0,100}}?\b(\d{{1,2}})(?: de ({MONTH}))?\s+"
                                rf"(?:al|hasta(?: el)?)\s+({DAY_MONTH})(?: de)? (20\d{{2}})\b")
EXAM_PRICE = re.compile(r"\bexamen de admision\b[^\n;]{0,85}?("
                        r"\$\s*\d[\d.,]*\d|\d[\d.,]*\s*(?:pesos|mxn))\b")
ADMISSION_CONTEXT = re.compile(r"\b(?:admision|nuevo ingreso|aspirantes?)\b")
EMAIL_KIND = r"correo(?: electronico)? (?:personal|institucional)"
REGISTRATION_EMAIL = re.compile(
    rf"\b(?:registrate|registrarse|registro|registrar)\b[^\n]{{0,150}}?\b({EMAIL_KIND})\b"
    rf"(?!\s*(?:o|y)\s+(?:correo\s+)?(?:personal|institucional))"
)
EVIDENCE_SHAPES = {"date": DATE, "price": MONEY, "duration": DURATION, "email_kind": re.compile(EMAIL_KIND)}


def requested_fact(question):
    words = set(tokens(question))
    plain = normalized(question)
    if {"tipo", "correo"} <= words:
        return "email_kind"
    if words & {"cuesta", "cuestan", "costo", "costos", "precio", "precios", "importe", "monto"}:
        return "price"
    if words & {"dura", "duran", "duraba", "duracion", "vigencia"} and (
        re.search(r"\bcuanto\b", plain) or "duracion" in words
    ):
        return "duration"
    if words & {"fecha", "fechas"} or re.match(r"^[¿\s]*(?:dime\s+)?(?:y\s+)?cuando\b", plain):
        return "date"
    return None


def supports_fact(text, kind):
    return bool(EVIDENCE_SHAPES[kind].search(normalized(text)))


def admission_facts(matches, question, year):
    """Extract cited options for one named event from the requested year."""
    words = set(tokens(question))
    kind = requested_fact(question)
    if not words & {"admision", "ingreso", "aspirantes"}:
        return {}
    explicit_dates = re.findall(DAY_MONTH, normalized(question))
    values = {}
    for fragment, document in matches:
        content = normalized(document["content"])
        if kind == "price" and "examen" in words and not words & {"ingles", "ubicacion", "inscripcion", "extra"}:
            for match in EXAM_PRICE.finditer(content):
                value = re.sub(r"\$\s+", "$", match[1])
                reply = f"El documento citado indica un importe de {value} para el examen de admisión de {year}."
                values.setdefault(reply, (fragment, document))
        if kind == "email_kind" and words & {"registro", "solicitud", "aspirantes"}:
            source_context = normalized(f'{document["title"]} {document["provenance"]["source_location"]}')
            for line in content.splitlines():
                if not (ADMISSION_CONTEXT.search(source_context) or ADMISSION_CONTEXT.search(line)):
                    continue
                for value in REGISTRATION_EMAIL.findall(line):
                    mailbox = value.rsplit(" ", 1)[-1]
                    reply = f"El documento citado pedía un correo electrónico {mailbox} para el registro de aspirantes de {year}."
                    values.setdefault(reply, (fragment, document))
        if kind != "date":
            continue
        if "resultados" in words and not words & {"registro", "requisitos", "inscripcion", "examen"}:
            for value in RESULT_DATE.findall(content):
                if value.endswith(f" {year}"):
                    values.setdefault(f"La convocatoria citada fijó el {value} para publicar los resultados.",
                                      (fragment, document))
        elif words & {"registro", "solicitud"} and not words & {"resultados", "requisitos", "inscripcion"}:
            for match in REGISTRATION_RANGE.finditer(content):
                day, month, last, observed = match.groups()
                if observed != year:
                    continue
                if any(date not in match[0] for date in explicit_dates):
                    continue
                if words & {"cierra", "cerraba", "cerro", "cierre", "limite", "vence", "termina"}:
                    reply = f"La convocatoria citada fijó el {last} de {year} como cierre del registro."
                elif month:
                    reply = f"La convocatoria citada fijó el registro del {day} de {month} al {last} de {year}."
                else:
                    continue
                values.setdefault(reply, (fragment, document))
    return values
