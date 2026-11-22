"""Vistas del portal de mantenimiento."""

from html import escape
from urllib.parse import urlencode


LABELS = {
    "queued": "En cola", "extracting": "Extrayendo", "extracted": "Extraído",
    "chunking": "Fragmentando", "chunked": "Fragmentado",
    "vectorizing": "Vectorizando", "ready": "Listo para revisión",
    "active": "Disponible en el kiosco", "retired": "Retirado",
    "failed": "Error", "error": "Error", "rejected": "Rechazado",
    "completed": "Completado", "running": "En proceso", "pending": "Pendiente",
    "mixed": "Con incidencias", "partial": "Con incidencias",
    "duplicate": "Ya registrado", "reused": "Ya registrado", "done": "Completado",
}

FIELDS = {
    "title": "Título", "source_url": "URL de procedencia", "publisher": "Entidad publicadora",
    "period": "Periodo descrito", "published_at": "Fecha de publicación",
    "retrieved_at": "Fecha de consulta", "topic": "Tema", "validity": "Vigencia",
}

VALIDITIES = {"unknown": "Sin verificar", "current": "Vigente", "historical": "Histórica"}


def esc(value):
    return escape(str(value if value is not None else ""), quote=True)


def title(version):
    return version.get("title") or version.get("original_name") or "Documento"


def state_badge(state):
    tone = ("success" if state in {"active", "completed", "done"} else
            "error" if state in {"error", "failed", "rejected"} else
            "warning" if state in {"ready", "mixed", "partial"} else "neutral")
    return f'<span class="badge {tone}">{esc(LABELS.get(state, state))}</span>'


def hidden(name, value):
    return f'<input type="hidden" name="{esc(name)}" value="{esc(value)}">'


def nav(value, current, href, label):
    marker = ' aria-current="page"' if value == current else ''
    return f'<a href="{href}"{marker}>{label}</a>'


def layout(heading, body, *, section="", csrf="", experiment=False, message=""):
    header = ""
    if csrf:
        header = f"""<header class="site-header"><div class="shell header-inner">
        <a class="brand" href="/">UPV <span>Mantenimiento</span></a>
        <nav aria-label="Mantenimiento">
          {nav("sources", section, "/", "Fuentes")}
          {nav("batches", section, "/batches", "Lotes")}
        </nav>
        <form method="post" action="/logout">{hidden('csrf', csrf)}
          <button class="quiet" type="submit">Cerrar sesión</button>
        </form>
        </div></header>"""
    profile = '<p class="notice">Perfil experimental. El kiosco no consulta estas fuentes.</p>' if experiment else ''
    notice = f'<p class="notice" role="status">{esc(message)}</p>' if message else ''
    return f"""<!doctype html>
    <html lang="es"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{esc(heading)} · UPV</title>
    <link rel="stylesheet" href="/static/portal.css">
    <script defer src="/static/portal.js"></script>
    </head><body><a class="skip" href="#main">Saltar al contenido</a>
    {header}<main id="main" class="shell" tabindex="-1">
    {profile}{notice}{body}</main></body></html>"""


def login(message=""):
    notice = f'<p class="notice error" role="alert">{esc(message)}</p>' if message else ''
    return """<div class="login">
    <p class="brand">UPV <span>Mantenimiento</span></p>
    <h1>Acceso de mantenimiento</h1>
    <p class="muted">Inicia sesión para administrar las fuentes del kiosco.</p>
    """ + notice + """
    <form action="/login" method="post" class="stack">
    <label>Contraseña de mantenimiento
      <input type="password" name="password" required maxlength="1024" autocomplete="current-password">
    </label>
    <button class="primary">Iniciar sesión</button>
    </form></div>"""


def select(name, options, selected="", *, label=None):
    out = "".join(
        f'<option value="{esc(value)}"{" selected" if value == selected else ""}>{esc(text)}</option>'
        for value, text in options.items()
    )
    return f'<label>{esc(label or FIELDS.get(name, name))}<select name="{name}">{out}</select></label>'


def field(name, value="", *, label=None, kind="text", required=False):
    req = " required" if required else ""
    maximum = 2048 if kind == "url" else 300
    return (f'<label>{esc(label or FIELDS.get(name, name))}'
            f'<input type="{kind}" name="{name}" value="{esc(value)}" maxlength="{maximum}"{req}></label>')


def paged(path, page, has_more, **filters):
    def link(number, label):
        return f'<a class="button" href="{path}?{esc(urlencode(filters | {"page": number}))}">{label}</a>'
    if page == 1 and not has_more:
        return ""
    previous = link(page - 1, "Anterior") if page > 1 else ""
    following = link(page + 1, "Siguiente") if has_more else ""
    return (f'<nav class="pagination" aria-label="Paginación">{previous}'
            f'<span>Página {page}</span>{following}</nav>')


def source_list(rows, query, state, topic, page, has_more):
    tools = f"""<div class="page-head">
      <div><h1>Fuentes de conocimiento</h1>
      <p class="muted">Consulta documentos, revisa su contenido y publica las versiones aprobadas.</p></div>
      <a class="button primary" href="/upload">Agregar PDF</a>
    </div>
    <form class="filter panel" action="/">
      {field('q', query, label='Buscar fuentes', kind='search')}
      {field('topic', topic, label='Tema')}
      {select('state', {'': 'Todos los estados'} | LABELS, state, label='Estado')}
      <button type="submit">Filtrar</button>
      <a href="/">Quitar filtros</a>
    </form>"""
    if not rows:
        filtered = query or state or topic
        heading = "Ninguna fuente coincide con los filtros" if filtered else "Aún no hay fuentes"
        description = "Prueba otra búsqueda o quita los filtros." if filtered else "Agrega un PDF para empezar a preparar conocimiento para el kiosco."
        return tools + f'<div class="empty panel"><h2>{heading}</h2><p>{description}</p></div>'
    items = []
    for row in rows:
        version_id = int(row["id"])
        metadata = row.get("metadata") or {}
        publisher = row.get("publisher") or metadata.get("publisher")
        revision = row.get("revision") or row.get("version") or f'#{version_id}'
        items.append(f"""<tr><td><a class="record" href="/versions/{version_id}">{esc(title(row))}</a>
        <small>{esc(publisher or "Procedencia por revisar")}</small></td>
        <td>{esc(row.get('period') or 'Sin periodo')}</td>
        <td>{esc(revision)}<small>{esc(row.get('page_count') or '—')} pág.</small></td>
        <td>{state_badge(row.get('state', ''))}</td></tr>""")
    return (tools + '<div class="table-wrap panel"><table><caption class="sr">Fuentes registradas</caption>'
            '<thead><tr><th scope="col">Documento</th><th scope="col">Periodo</th>'
            '<th scope="col">Versión</th><th scope="col">Estado</th></tr></thead>'
            f'<tbody>{"".join(items)}</tbody></table></div>'
            + paged("/", page, has_more, q=query, state=state, topic=topic))


def upload(csrf, max_files, per_file_mib, max_request_mib, batch_id=None, source_key=""):
    selection = hidden("batch_id", batch_id or "") + hidden("source_key", source_key)
    hint = f"Hasta {max_files} archivos por envío, {per_file_mib} MiB por archivo y {max_request_mib} MiB en total."
    return f"""<a class="back" href="/">Volver a fuentes</a>
    <h1>Agregar documentos PDF</h1>
    <p class="muted">Los documentos pasan a procesamiento y quedan disponibles para revisión antes de publicarse.</p>
    <form class="panel stack narrow" action="/upload" method="post" enctype="multipart/form-data"
          id="upload" data-max-files="{max_files}" data-max-file-mib="{per_file_mib}" data-max-request-mib="{max_request_mib}">
      {hidden('csrf', csrf)}{selection}
      <fieldset><legend>Procedencia común</legend>
      <div class="fields">
      {field('publisher')}
      {field('source_url', kind='url')}
      {field('period')}
      {field('topic')}
      {select('validity', VALIDITIES, 'unknown')}
      </div>
      <p class="muted help">Se aplicará a los archivos sin datos propios. Puedes completar los datos durante la revisión.</p>
      </fieldset>
      <label class="picker">Seleccionar archivos
        <input type="file" name="files" multiple accept=".pdf,application/pdf" aria-describedby="upload-limits" required>
      </label>
      <p id="upload-limits" class="muted help">{hint}</p>
      <div id="selected-files" class="stack"></div>
      <p id="upload-status" role="status" class="help"></p>
      <div><button class="primary" type="submit">Enviar a procesamiento</button></div>
    </form>"""


def batch_list(batches, page, has_more):
    rows = []
    for batch in batches:
        batch_id = int(batch["id"])
        rows.append(f"""<tr><td><a class="record" href="/batches/{batch_id}">Lote {batch_id}</a></td>
        <td>{esc(batch.get('created_at'))}</td>
        <td>{esc(batch.get('completed', 0))} de {esc(batch.get('total', 0))}
        <small>{esc(batch.get('errors', 0))} con error</small></td>
        <td>{state_badge(batch.get('state', ''))}</td></tr>""")
    head = """<div class="page-head"><div><h1>Lotes de documentos</h1>
      <p class="muted">Consulta el avance y vuelve a los archivos que requieren atención.</p></div>
      <a class="button primary" href="/upload">Agregar PDF</a></div>"""
    if not rows:
        return head + '<div class="empty panel"><h2>Aún no hay lotes</h2><p>Los envíos aparecerán cuando agregues documentos.</p></div>'
    return (head + '<div class="table-wrap panel"><table><caption class="sr">Lotes de procesamiento</caption>'
            '<thead><tr><th scope="col">Lote</th><th scope="col">Creado</th>'
            '<th scope="col">Avance</th><th scope="col">Estado</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
            + paged("/batches", page, has_more))


def batch_detail(batch, csrf):
    batch_id = int(batch["id"])
    items = batch.get("items", [])
    rows = []
    ready_states = {"ready", "active", "retired", "done", "completed", "duplicate", "reused"}
    error_states = {"error", "failed", "rejected"}
    pending = sum(1 for item in items if item.get("state") not in ready_states | error_states)
    errors = sum(1 for item in items if item.get("state") in error_states)
    ready = len(items) - pending - errors
    for item in items:
        state = item.get("state", "")
        name = esc(item.get("name") or "Archivo")
        version_id, job_id = item.get("version_id"), item.get("job_id")
        link = f'<a class="record" href="/versions/{int(version_id)}">{name}</a>' if version_id else name
        duplicate = '<small>Este archivo ya está registrado</small>' if item.get("duplicate") else ""
        error = esc(item.get("error"))
        select_retry = (f'<label class="retry-item"><input type="checkbox" name="jobs" value="{int(job_id)}" checked>'
                        f'<span>Reintentar<span class="sr"> {name}</span></span></label>'
                        if job_id and state in {"error", "failed"} else '')
        rows.append(f'<tr><td>{link}{duplicate}</td><td>{state_badge(state)}</td>'
                    f'<td class="wrap">{error}{select_retry}</td></tr>')
    retry = '<button type="submit">Reintentar seleccionados</button>' if any('retry-item' in row for row in rows) else ""
    return f"""<a class="back" href="/batches">Volver a lotes</a>
    <div class="page-head"><div><h1>Procesamiento de documentos</h1>
    <p class="muted">Lote {batch_id} · {len(items)} archivos</p></div>
    <a class="button" href="/upload?batch={batch_id}">Agregar al lote</a></div>
    <div class="batch-summary" data-batch="{batch_id}" data-csrf="{esc(csrf)}">
      <p id="batch-progress" role="status">{ready} preparados · {pending} en proceso · {errors} con error</p>
      <progress aria-label="Archivos con resultado" value="{ready + errors}" max="{max(len(items), 1)}"></progress>
      <a href="/batches/{batch_id}">Actualizar estado</a>
    </div>
    <form method="post" action="/batches/{batch_id}/retry" class="stack">
      {hidden('csrf', csrf)}
      <div class="table-wrap panel"><table><caption class="sr">Archivos del lote {batch_id}</caption>
      <thead><tr><th scope="col">Archivo</th><th scope="col">Estado</th>
      <th scope="col">Detalles</th></tr></thead>
      <tbody id="batch-items">{"".join(rows)}</tbody></table></div>
      <div id="batch-retry">{retry}</div>
    </form>"""


def metadata_view(version):
    metadata = version.get("metadata") or {}
    entries = "".join(
        f'<dt>{esc(label)}</dt><dd>{esc(VALIDITIES.get(metadata.get(name), metadata.get(name)) if name == "validity" else metadata.get(name) or version.get(name) or "—")}</dd>'
        for name, label in FIELDS.items()
    )
    aliases = version.get("aliases") or []
    provenance = ("<dt>Referencias registradas</dt><dd>" +
                  "<br>".join(esc(alias) for alias in aliases) + "</dd>") if aliases else ""
    return f'<dl class="facts">{entries}{provenance}<dt>SHA-256</dt><dd class="digest">{esc(version.get("sha256"))}</dd></dl>'


def metadata_form(version, csrf):
    version_id = int(version["id"])
    metadata = version.get("metadata") or {}
    values = version | metadata
    fields = "".join(field(name, values.get(name), kind="url" if name == "source_url" else "text", required=name == "title")
                     for name in FIELDS if name != "validity")
    return f"""<details><summary>Editar metadatos</summary>
    <form class="stack" method="post" action="/versions/{version_id}/metadata">
      {hidden('csrf', csrf)}{hidden('fingerprint', version.get('fingerprint'))}
      <div class="fields">{fields}
      {select('validity', VALIDITIES, values.get('validity', 'unknown'))}</div>
      <p class="muted help">Los cambios vuelven a enviar la versión a procesamiento.</p>
      <div><button type="submit">Guardar metadatos</button></div>
    </form></details>"""


def page_nav(version_id, tab, current, last):
    prev = f'<a class="button" href="?tab={tab}&amp;page={current - 1}">Página anterior</a>' if current > 1 else ""
    following = f'<a class="button" href="?tab={tab}&amp;page={current + 1}">Página siguiente</a>' if current < last else ""
    return f"""<div class="pagination page-tools">{prev}
    <form method="get" action="/versions/{version_id}">{hidden('tab', tab)}
    <label>Página <input name="page" type="number" min="1" max="{last}" value="{current}" required></label>
    <button>Ir</button></form>{following}
    <a href="/versions/{version_id}/original">Descargar PDF original</a></div>"""


def passages(version, tab, page):
    version_id = int(version["id"])
    page_count = version.get("page_count") or 0
    if not page_count:
        return '<p class="notice">El texto aparecerá cuando termine la extracción.</p>'
    if tab == "fragments":
        records = version.get("chunks", [])
        no_results = "No hay fragmentos en esta página."
    else:
        records = version.get("elements", [])
        no_results = "No se encontró texto en esta página."
    elements = []
    for record in records:
        first = record.get("page_start") or record.get("page")
        last = record.get("page_end") or first
        if first and first <= page <= last:
            section = record.get("section")
            locator = f"p. {first}" if first == last else f"pp. {first} a {last}"
            elements.append(f'<article class="passage"><p class="location">{esc(section or "Texto")} · {locator}</p>'
                            f'<p>{esc(record.get("text"))}</p></article>')
    content = "".join(elements) or f'<p class="notice">{no_results}</p>'
    return f"""<div class="stack">{page_nav(version_id, tab, page, page_count)}
    <div class="review-grid">
      <figure class="pdf-preview">
        <figcaption>Página original {page}</figcaption>
        <img src="/versions/{version_id}/pages/{page}" alt="Página {page} del documento original" data-preview>
        <p hidden data-preview-error>La vista previa no está disponible. Puedes descargar el PDF original.</p>
      </figure>
      <section aria-label="{"Fragmentos" if tab == "fragments" else "Texto extraído"}" class="passages">{content}</section>
    </div></div>"""


def versions_view(version, comparison=None):
    version_id = int(version["id"])
    out = []
    for row in version.get("versions", []):
        row_id = int(row["id"])
        compare = (f' · <a href="?tab=versions&amp;compare={row_id}">Comparar con esta versión</a>'
                   if row_id != version_id else " · Versión abierta")
        out.append(f'<li><a href="/versions/{row_id}">{esc(title(row))} · #{row_id}</a> '
                   f'{state_badge(row.get("state", ""))}{compare}</li>')
    comparison_html = (f'<div class="review-grid"><section><h3>Versión #{version_id}</h3>{metadata_view(version)}</section>'
                       f'<section><h3>Versión #{int(comparison["id"])}</h3>{metadata_view(comparison)}</section></div>'
                       if comparison else "")
    return f'<h2>Versiones de la fuente</h2><ul class="history">{"".join(out)}</ul>{comparison_html}'


def review_controls(version, csrf, experiment):
    version_id = int(version["id"])
    state = version.get("state")
    if experiment:
        return '<p class="notice">Las versiones del ensayo se conservan para la evaluación.</p>'
    metadata = version | (version.get("metadata") or {})
    eligible = all(metadata.get(key) for key in ("title", "publisher", "source_url"))
    actions = {
        "publish": ("Aprobar y publicar", "Esta versión quedará disponible para las consultas del kiosco."),
        "return": ("Devolver a revisión", "Registra el motivo para que el documento pueda volver a revisarse."),
        "retire": ("Retirar del kiosco", "Esta versión dejará de estar disponible para nuevas consultas."),
    }
    allowed = []
    if state == "ready":
        allowed = ["publish", "return"] if eligible else ["return"]
    elif state == "active":
        allowed = ["retire"]
    explanation = ('<p class="notice">Falta verificar la procedencia. Completa los metadatos para poder publicar.</p>'
                   if state == "ready" and not eligible else "")
    cards = []
    for action in allowed:
        label, description = actions[action]
        confirmation = (
            '<label class="confirm"><input type="checkbox" name="verified" value="1" required>'
            '<span>Verifiqué el original, la procedencia pública y la vigencia de esta versión.</span></label>'
            if action == "publish" else ""
        )
        cards.append(f"""<details><summary>{label}</summary>
        <form method="post" action="/versions/{version_id}/{action}" class="stack narrow">
          {hidden('csrf', csrf)}{hidden('fingerprint', version.get('fingerprint'))}
          <p>{esc(description)}</p>
          {field('reviewer', label='Nombre de quien revisa', required=True)}
          <label>Nota de revisión<textarea name="notes" rows="3" required maxlength="2000"></textarea></label>
          {confirmation}
          <div><button class="{'primary' if action == 'publish' else ''}" type="submit">{label}</button></div>
        </form></details>""")
    if not explanation and not cards:
        return ""
    return f'<section class="panel stack"><h2>Revisión</h2>{explanation}{"".join(cards)}</section>'


def version_detail(version, csrf, tab, page, experiment, comparison=None):
    version_id = int(version["id"])
    badge = state_badge(version.get("state", ""))
    tabs = {"metadata": "Metadatos", "content": "Contenido", "fragments": "Fragmentos", "versions": "Versiones"}
    navigation = "".join(nav(name, tab, f"?tab={name}", label) for name, label in tabs.items())
    if tab in {"content", "fragments"}:
        body = passages(version, tab, page)
    elif tab == "versions":
        body = versions_view(version, comparison)
    else:
        editing = (metadata_form(version, csrf) if version.get("state") not in {"active", "retired"} else "")
        body = metadata_view(version) + editing
    review_rows = []
    for review in version.get("reviews", []):
        decisions = {"approve": "Aprobación", "approved": "Aprobación", "publish": "Publicación",
                     "retire": "Retirada", "retired": "Retirada", "return": "Devuelto a revisión",
                     "returned": "Devuelto a revisión"}
        decision = decisions.get(review.get("decision"), review.get("decision"))
        review_rows.append(f'<li><strong>{esc(decision)}</strong> · {esc(review.get("reviewer"))}'
                           f' · {esc(review.get("created_at"))}<p>{esc(review.get("notes"))}</p></li>')
    history = f'<section class="panel"><h2>Historial de revisión</h2><ul class="history">{"".join(review_rows)}</ul></section>' if review_rows else ""
    source_key = version.get("source_key")
    new = (f'<a class="button" href="/upload?{esc(urlencode({"source": source_key}))}">Agregar versión</a>'
           if source_key else "")
    return f"""<a class="back" href="/">Volver a fuentes</a>
    <div class="page-head"><div><h1>{esc(title(version))}</h1>
    <p class="version-heading">Versión #{version_id} {badge}</p></div>{new}</div>
    <div class="stack spaced">
    <section class="panel stack">
      <nav class="tabs" aria-label="Información de la versión">{navigation}</nav>{body}
    </section>
    {review_controls(version, csrf, experiment)}{history}
    </div>"""
