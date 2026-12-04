"""Vistas del portal de mantenimiento."""

from html import escape
from datetime import datetime
from urllib.parse import urlencode


STATUS_GROUPS = {
    "available": ("Disponibles", ("active",)),
    "errors": ("Con errores", ("error", "failed", "rejected")),
    "disabled": ("Deshabilitados", ("ready", "retired")),
}

FIELDS = {
    "title": "Título", "source_url": "URL de procedencia", "publisher": "Entidad publicadora",
    "period": "Periodo", "published_at": "Fecha de publicación",
    "retrieved_at": "Fecha de consulta", "topic": "Tema", "validity": "Vigencia",
}

VALIDITIES = {"unknown": "Sin verificar", "current": "Vigente", "historical": "Histórica"}


def esc(value):
    return escape(str(value if value is not None else ""), quote=True)


def title(version):
    return version.get("title") or version.get("original_name") or "Documento"


def state_badge(state):
    if state == "active":
        label, tone = "Disponible", "success"
    elif state in STATUS_GROUPS["errors"][1]:
        label, tone = "Con error", "error"
    elif state in STATUS_GROUPS["disabled"][1]:
        label, tone = "Deshabilitado", "neutral"
    else:
        label, tone = "Procesando", "pending"
    return f'<span class="badge {tone}">{label}</span>'


def brand():
    return ('<img class="brand-logo" src="/upv-logo.png" width="360" height="137" alt="">'
            '<span class="brand-name"><strong>Universidad Politécnica de Victoria</strong>'
            '<small>Administración del kiosco</small></span>')


def hidden(name, value):
    return f'<input type="hidden" name="{esc(name)}" value="{esc(value)}">'


def nav(value, current, href, label):
    marker = ' aria-current="page"' if value == current else ''
    return f'<a href="{href}"{marker}>{label}</a>'


def layout(heading, body, *, section="", csrf="", message=""):
    header = ""
    if csrf:
        header = f"""<header class="site-header"><div class="upv-shell header-inner">
        <a class="upv-brand" href="/admin/">{brand()}</a>
        <nav aria-label="Administración">
          {nav("sources", section, "/admin/", "Documentos")}
          {nav("batches", section, "/admin/batches", "Lotes")}
        </nav>
        <div class="header-actions"><a href="/">Ver kiosco</a>
        <form method="post" action="/admin/logout">{hidden('csrf', csrf)}
          <button class="quiet" type="submit">Cerrar sesión</button>
        </form></div>
        </div></header>"""
    notice = f'<p class="notice" role="status">{esc(message)}</p>' if message else ''
    return f"""<!doctype html>
    <html lang="es"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{esc(heading)} · UPV</title>
    <link rel="icon" type="image/vnd.microsoft.icon" href="/favicon.ico">
    <link rel="icon" type="image/png" sizes="64x64" href="/favicon.png">
    <link rel="stylesheet" href="/ui.css">
    <link rel="stylesheet" href="/admin/static/portal.css">
    <script defer src="/admin/static/portal.js"></script>
    </head><body><a class="skip" href="#main">Saltar al contenido</a>
    {header}<main id="main" class="upv-shell" tabindex="-1">
    {notice}{body}</main></body></html>"""


def login(message=""):
    notice = f'<p class="notice error" role="alert">{esc(message)}</p>' if message else ''
    return f"""<div class="login">
    <div class="upv-brand">{brand()}</div>
    <h1>Inicia sesión</h1>
    <p class="muted">Inicia sesión para administrar las fuentes del kiosco.</p>
    """ + notice + """
    <form action="/admin/login" method="post" class="stack">
    <label>Contraseña de administrador
      <input type="password" name="password" required maxlength="1024" autocomplete="current-password">
    </label>
    <button class="primary">Iniciar sesión</button>
    </form><p><a href="/">Volver al kiosco</a></p></div>"""


def field(name, value="", *, label=None, kind="text", placeholder=""):
    example = f' placeholder="{esc(placeholder)}"' if placeholder else ""
    return (f'<label>{esc(label or FIELDS.get(name, name))}'
            f'<input type="{kind}" name="{name}" value="{esc(value)}" maxlength="300"{example}></label>')


def optional_fields(values):
    return (field("topic", values.get("topic"), placeholder="Ej. Admisión")
            + field("period", values.get("period"), placeholder="Ej. Septiembre–diciembre 2026"))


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
    filters = {"q": query, "topic": topic}
    status_links = []
    for key, label in [("", "Todos"), *((key, group[0]) for key, group in STATUS_GROUPS.items())]:
        params = {name: value for name, value in (filters | {"state": key}).items() if value}
        destination = "/admin/" + (f"?{esc(urlencode(params))}" if params else "")
        status_links.append(nav(key, state, destination, label))
    tools = f"""<div class="page-head">
      <div><h1>Documentos del kiosco</h1>
      <p class="muted">Consulta los PDF y su disponibilidad para responder preguntas.</p></div>
      <a class="button primary" href="/admin/upload">Agregar PDF</a>
    </div>
    <nav class="tabs status-tabs" aria-label="Estado de los documentos">{"".join(status_links)}</nav>
    <form class="filter" action="/admin/" role="search">
      {hidden('state', state)}{hidden('topic', topic)}
      {field('q', query, label='Buscar documentos', kind='search', placeholder='Nombre, tema o periodo')}
      <button type="submit">Buscar</button>
      {'<a href="/admin/">Limpiar búsqueda</a>' if query or topic else ''}
    </form>"""
    if not rows:
        filtered = query or state or topic
        heading = "No hay documentos en esta vista" if filtered else "Aún no hay documentos"
        description = ("Prueba otra búsqueda o consulta Todos." if filtered else
                       'Los PDF aparecen aquí al terminar el procesamiento. <a href="/admin/batches">Ver lotes</a>.')
        return tools + f'<div class="empty panel"><h2>{heading}</h2><p>{description}</p></div>'
    items = []
    for row in rows:
        version_id = int(row["id"])
        metadata = row.get("metadata") or {}
        count = row.get("page_count")
        details = " · ".join(esc(value) for value in
                             (metadata.get("topic"), row.get("period"), f"{count} pág." if count else None) if value)
        subtitle = f"<small>{details}</small>" if details else ""
        items.append(f"""<li class="catalog-row"><a class="record" href="/admin/versions/{version_id}">
        <strong>{esc(title(row))}</strong>{subtitle}</a>
        {state_badge(row.get('state', ''))}</li>""")
    return (tools + f'<ul class="catalog panel" aria-label="Documentos registrados">{"".join(items)}</ul>'
            + paged("/admin/", page, has_more, q=query, state=state, topic=topic))


def upload(csrf, max_files, per_file_mib, max_request_mib, batch_id=None, source_key=""):
    selection = hidden("batch_id", batch_id or "") + hidden("source_key", source_key)
    limit = 1 if source_key else max_files
    hint = (f"Un PDF de hasta {per_file_mib} MiB." if source_key else
            f"Hasta {limit} PDF por envío, {per_file_mib} MiB por archivo y {max_request_mib} MiB en total.")
    back = f"/admin/batches/{batch_id}" if batch_id else "/admin/"
    back_label = "Volver al lote" if batch_id else "Volver a documentos"
    heading = "Agregar una versión" if source_key else "Agregar documentos PDF"
    return f"""<a class="back" href="{back}">{back_label}</a>
    <div class="page-head"><div><h1>{heading}</h1>
    <p class="muted">Carga documentos públicos para el catálogo del kiosco.</p></div></div>
    <form class="upload-layout" action="/admin/upload" method="post" enctype="multipart/form-data"
          id="upload" data-max-files="{limit}" data-max-file-mib="{per_file_mib}" data-max-request-mib="{max_request_mib}">
      {hidden('csrf', csrf)}{selection}
      <section class="panel stack upload-main" aria-label="Archivos y opciones">
        <div class="drop-zone" id="drop-zone">
          <h2>Selecciona tus PDF</h2>
          <p class="muted drag-hint" hidden>Arrástralos aquí o búscalos en tu equipo.</p>
          <label class="file-picker"><span class="button">Seleccionar archivos</span>
            <input type="file" name="files" {'multiple' if not source_key else ''} accept=".pdf,application/pdf"
                   aria-describedby="upload-limits" required>
          </label>
          <p id="upload-limits" class="muted help">{hint}</p>
        </div>
        <ul id="selected-files" class="file-list" aria-label="Archivos seleccionados" hidden></ul>
        <p id="upload-issues" role="alert" class="notice error" hidden></p>
        <details class="file-options" hidden>
          <summary>Tema y periodo <span>Opcionales</span></summary>
          <p class="muted help">Se aplican a todos los PDF de este envío.</p>
          <fieldset class="fields" disabled>{optional_fields({})}</fieldset>
        </details>
      </section>
      <aside class="panel upload-summary" aria-label="Resumen del envío">
        <h2>Resumen del envío</h2>
        <p class="muted" id="upload-count" role="status" hidden>Sin archivos seleccionados</p>
        <p class="muted help">Podrás seguir el avance en el lote. El kiosco usa los PDF con procedencia pública registrada.</p>
        <button class="primary" type="submit">Enviar a procesamiento</button>
        <p id="upload-status" role="status" class="help" hidden></p>
      </aside>
    </form>"""


def batch_list(batches, page, has_more):
    rows = []
    for batch in batches:
        batch_id = int(batch["id"])
        created = datetime.fromisoformat(batch["created_at"]).astimezone().strftime("%d/%m/%Y · %H:%M")
        rows.append(f"""<li class="catalog-row"><a class="record" href="/admin/batches/{batch_id}">
        <strong>Lote {batch_id}</strong><small>{created}</small></a>
        <p class="muted">{batch_summary(batch)}</p></li>""")
    head = """<div class="page-head"><div><h1>Lotes de documentos</h1>
      <p class="muted">Consulta el avance y vuelve a los archivos que requieren atención.</p></div>
      <a class="button primary" href="/admin/upload">Agregar PDF</a></div>"""
    if not rows:
        return head + '<div class="empty panel"><h2>Aún no hay lotes</h2><p>Los envíos aparecerán cuando agregues documentos.</p></div>'
    return (head + f'<ul class="catalog panel" aria-label="Lotes de procesamiento">{"".join(rows)}</ul>'
            + paged("/admin/batches", page, has_more))


def batch_summary(batch):
    pending = batch["total"] - batch["completed"] - batch["errors"]
    return " · ".join(
        f"{count} {singular if count == 1 else plural}"
        for count, singular, plural in [
            (pending, "en proceso", "en proceso"),
            (batch["available"], "disponible", "disponibles"),
            (batch["errors"], "con error", "con errores"),
            (batch["disabled"], "deshabilitado", "deshabilitados"),
        ] if count
    ) or "Sin archivos"


def batch_items(items):
    rows = []
    retryable = False
    for item in items:
        state = item.get("state", "")
        name = esc(item.get("name") or "Archivo")
        version_id, job_id = item.get("version_id"), item.get("job_id")
        link = f'<a class="record" href="/admin/versions/{int(version_id)}">{name}</a>' if version_id else name
        duplicate = '<small>Este archivo ya está registrado</small>' if item.get("duplicate") else ""
        error = esc(item.get("error"))
        select_retry = (f'<label class="retry-item"><input type="checkbox" name="jobs" value="{int(job_id)}" checked>'
                        f'<span>Reintentar<span class="sr"> {name}</span></span></label>'
                        if job_id and state in {"error", "failed"} else '')
        retryable = retryable or bool(select_retry)
        note = (f'<p class="file-error">{error}</p>' if error else
                '<small>Consulta la ficha para ver por qué está deshabilitado.</small>' if state == "ready" else "")
        rows.append(f'<li class="catalog-row"><div>{link}{duplicate}{note}{select_retry}</div>'
                    f'{state_badge(state)}</li>')
    retry = '<button type="submit">Reintentar seleccionados</button>' if retryable else ""
    return "".join(rows), retry


def batch_detail(batch, csrf):
    batch_id = int(batch["id"])
    rows, retry = batch_items(batch["items"])
    finished = batch["completed"] + batch["errors"]
    return f"""<a class="back" href="/admin/batches">Volver a lotes</a>
    <div class="page-head"><div><h1>Procesamiento de documentos</h1>
    <p class="muted">Lote {batch_id} · {batch['total']} archivos</p></div>
    <a class="button" href="/admin/upload?batch={batch_id}">Agregar al lote</a></div>
    <div class="batch-summary" data-batch="{batch_id}" data-csrf="{esc(csrf)}">
      <p id="batch-progress" role="status">{batch_summary(batch)}</p>
      <progress aria-label="Archivos con resultado" value="{finished}" max="{max(batch['total'], 1)}"></progress>
      <a href="/admin/batches/{batch_id}">Actualizar estado</a>
    </div>
    <form method="post" action="/admin/batches/{batch_id}/retry" class="stack">
      {hidden('csrf', csrf)}
      <ul id="batch-items" class="catalog panel" aria-label="Archivos del lote {batch_id}">{rows}</ul>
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
    return f"""<details><summary>Editar tema y periodo</summary>
    <form class="stack" method="post" action="/admin/versions/{version_id}/metadata">
      {hidden('csrf', csrf)}{hidden('fingerprint', version.get('fingerprint'))}
      <div class="fields">{optional_fields(values)}</div>
      <p class="muted help">Si cambias el periodo, el PDF vuelve a procesarse.</p>
      <div><button type="submit">Guardar cambios</button></div>
    </form></details>"""


def page_nav(version_id, tab, current, last):
    prev = f'<a class="button" href="?tab={tab}&amp;page={current - 1}">Página anterior</a>' if current > 1 else ""
    following = f'<a class="button" href="?tab={tab}&amp;page={current + 1}">Página siguiente</a>' if current < last else ""
    return f"""<nav class="pagination page-tools" aria-label="Páginas del documento"><div class="page-sequence">{prev}
    <form method="get" action="/admin/versions/{version_id}" aria-label="Ir a una página">{hidden('tab', tab)}
    <label>Página <input name="page" type="number" min="1" max="{last}" value="{current}" required></label>
    <button>Ir</button></form>{following}</div>
    <a class="button page-original" href="/admin/versions/{version_id}/original">Descargar PDF original</a></nav>"""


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
        <img src="/admin/versions/{version_id}/pages/{page}" alt="Página {page} del documento original" data-preview>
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
        out.append(f'<li><a href="/admin/versions/{row_id}">{esc(title(row))} · #{row_id}</a> '
                   f'{state_badge(row.get("state", ""))}{compare}</li>')
    comparison_html = (f'<div class="review-grid"><section><h3>Versión #{version_id}</h3>{metadata_view(version)}</section>'
                       f'<section><h3>Versión #{int(comparison["id"])}</h3>{metadata_view(comparison)}</section></div>'
                       if comparison else "")
    return f'<h2>Versiones de la fuente</h2><ul class="history">{"".join(out)}</ul>{comparison_html}'


def retire_control(version, csrf):
    if version.get("state") != "active":
        return ""
    return f"""<section class="panel stack">
      <details><summary>Deshabilitar en el kiosco</summary>
        <p>Esta versión dejará de aparecer en las nuevas consultas.</p>
        <form method="post" action="/admin/versions/{int(version['id'])}/retire" class="stack narrow">
          {hidden('csrf', csrf)}{hidden('fingerprint', version.get('fingerprint'))}
          <label>Motivo<textarea name="notes" rows="3" required maxlength="2000"></textarea></label>
          <div><button type="submit">Deshabilitar documento</button></div>
        </form>
      </details>
    </section>"""


def extraction_notice(version):
    extraction = version.get("extraction") or {}
    missing = extraction.get("missing_pages") or []
    warnings = list(dict.fromkeys(extraction.get("warnings") or []))
    if not (extraction.get("status") == "partial_success" or missing or warnings):
        return ""
    detail = (f'<p>Páginas sin texto recuperado: {esc(", ".join(map(str, missing)))}.</p>'
              if missing else "")
    if warnings:
        items = "".join(f"<li>{esc(warning)}</li>" for warning in warnings)
        detail += f"<details><summary>Ver avisos de extracción</summary><ul>{items}</ul></details>"
    heading = "Extracción parcial" if extraction.get("status") == "partial_success" or missing else "Avisos de extracción"
    return (f'<section class="panel stack"><h2>{heading}</h2>'
            '<p>Consulta las páginas y tablas del PDF original para resolver los avisos.</p>'
            f'{detail}</section>')


def version_detail(version, csrf, tab, page, comparison=None):
    version_id = int(version["id"])
    badge = state_badge(version.get("state", ""))
    tabs = {"metadata": "Resumen", "content": "Contenido", "fragments": "Fragmentos", "versions": "Versiones"}
    navigation = "".join(nav(name, tab, f"?tab={name}", label) for name, label in tabs.items())
    if tab in {"content", "fragments"}:
        body = passages(version, tab, page)
    elif tab == "versions":
        body = versions_view(version, comparison)
    else:
        editing = (metadata_form(version, csrf) if version.get("state") in {"active", "ready", "queued", "error"} else "")
        origin = version.get("metadata") or {}
        notice = ('<p class="notice">Este PDF necesita una procedencia pública registrada para habilitarse.</p>'
                  if version.get("state") == "ready" and not origin.get("source_url") else "")
        body = (notice + f'<p><a href="/admin/versions/{version_id}/original">Descargar PDF original</a></p>'
                + editing + '<details><summary>Ver registro y procedencia</summary>'
                + metadata_view(version) + '</details>')
    review_rows = []
    for review in version.get("reviews", []):
        decisions = {"approve": "Aprobación", "approved": "Publicación", "publish": "Publicación",
                     "retire": "Retirada", "retired": "Retirada", "return": "Devuelto a revisión",
                     "returned": "Devuelto a revisión"}
        decision = decisions.get(review.get("decision"), review.get("decision"))
        review_rows.append(f'<li><strong>{esc(decision)}</strong> · {esc(review.get("reviewer"))}'
                           f' · {esc(review.get("created_at"))}<p>{esc(review.get("notes"))}</p></li>')
    history = f'<section class="panel"><h2>Historial de publicación</h2><ul class="history">{"".join(review_rows)}</ul></section>' if review_rows else ""
    source_key = version.get("source_key")
    new = (f'<a class="button" href="/admin/upload?{esc(urlencode({"source": source_key}))}">Agregar versión</a>'
           if source_key else "")
    return f"""<a class="back" href="/admin/">Volver a documentos</a>
    <div class="page-head"><div><h1>{esc(title(version))}</h1>
    <p class="version-heading">Versión #{version_id} {badge}</p></div>{new}</div>
    <div class="stack spaced">
    {extraction_notice(version)}
    <section class="panel stack">
      <nav class="tabs" aria-label="Información de la versión">{navigation}</nav>{body}
    </section>
    {retire_control(version, csrf)}{history}
    </div>"""
