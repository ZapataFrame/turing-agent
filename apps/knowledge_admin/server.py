"""Serve the local PDF knowledge maintenance portal."""

import argparse
import asyncio
import hmac
import json
import os
from pathlib import Path
import re
import secrets
from tempfile import TemporaryDirectory
from time import monotonic

from aiohttp import web

from ingestion.pdf_rag_store import Store
from . import views

STATIC = Path(__file__).parent
MIB = 1024 * 1024
FILES, FILE_MIB, REQUEST_MIB = 20, 50, 150
COOKIE = "upv_maintenance"
SESSION_SECONDS = 1800
POLICY = ("default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; "
          "connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
FIELDS = {"title", "source_url", "publisher", "period", "published_at", "retrieved_at", "topic", "validity"}


def number(value, default=1):
    try:
        return min(1_000_000, max(1, int(value)))
    except (TypeError, ValueError):
        return default


def metadata(fields):
    if not isinstance(fields, dict):
        raise ValueError("Metadatos inválidos")
    result = {}
    for name, value in fields.items():
        if name == "publication_date":
            name = "published_at"
        if name in FIELDS:
            if not isinstance(value, str) or len(value) > (2048 if name == "source_url" else 500):
                raise ValueError("Metadatos inválidos")
            result[name] = value.strip()
    return result


def create_app(store, password):
    if not isinstance(password, str) or not 12 <= len(password) <= 1024:
        raise ValueError("Configura una contraseña de mantenimiento de al menos 12 caracteres")
    experiment = store.profile == "experiment"
    sessions = {}
    login_after = 0.0

    def page(request, heading, body, section="", message="", status=200):
        return web.Response(text=views.layout(heading, body, section=section,
                            csrf=request.get("csrf", ""), experiment=experiment, message=message),
                            content_type="text/html", status=status)

    @web.middleware
    async def protect(request, handler):
        try:
            if not re.fullmatch(r"127\.0\.0\.1(?::[0-9]{1,5})?", request.host):
                raise web.HTTPBadRequest()
            if request.method == "POST" and request.headers.get("Origin") != f"http://{request.host}":
                raise web.HTTPForbidden()
            now = monotonic()
            key = request.cookies.get(COOKIE)
            entry = sessions.get(key)
            if entry and entry[1] > now:
                request["csrf"] = entry[0]
                sessions[key] = (entry[0], now + SESSION_SECONDS)
            if ("csrf" not in request and request.path != "/login"
                    and not request.path.startswith("/static/")):
                if request.headers.get("Accept") == "application/json":
                    raise web.HTTPUnauthorized()
                raise web.HTTPSeeOther("/login")
            response = await handler(request)
        except web.HTTPException as exc:
            response = exc
        except KeyError:
            response = web.HTTPNotFound()
        except ValueError as exc:
            if request.headers.get("Accept") == "application/json":
                response = web.json_response({"error": str(exc)}, status=400)
            else:
                response = page(request, "Operación pendiente", '<p><a href="/">Volver a fuentes</a></p>',
                                message=str(exc), status=400)
        response.headers.update({
            "Content-Security-Policy": POLICY, "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "same-origin", "Cache-Control": "no-store",
        })
        return response

    app = web.Application(middlewares=[protect], client_max_size=16 * 1024)

    def csrf(request, value):
        if not request.get("csrf") or not hmac.compare_digest(str(value), request["csrf"]):
            raise web.HTTPForbidden()

    async def login(request):
        nonlocal login_after
        if request.method == "GET":
            return page(request, "Acceso", views.login())
        now = monotonic()
        if now < login_after:
            return page(request, "Acceso", views.login("Vuelve a intentarlo en unos segundos."), status=429)
        form = await request.post()
        supplied = form.get("password")
        if not isinstance(supplied, str) or not hmac.compare_digest(supplied.encode(), password.encode()):
            login_after = now + 2
            return page(request, "Acceso", views.login("Contraseña incorrecta."), status=401)
        for key, (_, expiry) in list(sessions.items()):
            if expiry <= now or key == request.cookies.get(COOKIE):
                del sessions[key]
        if len(sessions) >= 32:
            del sessions[min(sessions, key=lambda key: sessions[key][1])]
        key = secrets.token_urlsafe(32)
        sessions[key] = (secrets.token_urlsafe(32), now + SESSION_SECONDS)
        response = web.HTTPSeeOther("/")
        response.set_cookie(COOKIE, key, httponly=True, samesite="Strict", max_age=SESSION_SECONDS)
        return response

    async def logout(request):
        form = await request.post()
        csrf(request, form.get("csrf"))
        sessions.pop(request.cookies.get(COOKIE), None)
        response = web.HTTPSeeOther("/login")
        response.del_cookie(COOKIE)
        return response

    async def static(request):
        name = request.match_info["name"]
        if name not in {"portal.js", "portal.css"}:
            raise web.HTTPNotFound()
        return web.FileResponse(STATIC / name)

    async def sources(request):
        query = request.query
        current = number(query.get("page"))
        search, state, topic = (query.get(key, "")[:300] for key in ("q", "state", "topic"))
        rows = await asyncio.to_thread(store.sources, search, state, 26, (current - 1) * 25, topic=topic)
        return page(request, "Fuentes", views.source_list(rows[:25], search, state, topic, current, len(rows) > 25),
                    "sources")

    async def upload(request):
        if request.method == "GET":
            batch = number(request.query.get("batch")) if "batch" in request.query else None
            return page(request, "Agregar PDF", views.upload(request["csrf"], FILES, FILE_MIB,
                        REQUEST_MIB, batch, request.query.get("source", "")[:2048]), "sources")
        body = await request.multipart()
        batch = None
        fields = {}
        individual = []
        total = 0
        count = 0
        verified = False
        with TemporaryDirectory(dir=store.root) as folder:
            while (part := await body.next()) is not None:
                name = part.name
                if name != "files":
                    if count or name in fields or len(fields) >= 20:
                        raise ValueError("Orden o campos de carga inválidos")
                    raw = bytearray()
                    while data := await part.read_chunk(8192):
                        raw.extend(data)
                        if len(raw) > 64 * 1024:
                            raise web.HTTPRequestEntityTooLarge(max_size=65536, actual_size=len(raw))
                    total += len(raw)
                    fields[name] = raw.decode("utf-8")
                    continue
                if not verified:
                    csrf(request, fields.get("csrf"))
                    verified = True
                    individual = json.loads(fields.get("file_metadata") or "[]")
                    if not isinstance(individual, list) or len(individual) > FILES:
                        raise ValueError("Metadatos por archivo inválidos")
                    existing = fields.get("batch_id")
                    if existing:
                        batch = number(existing)
                        await asyncio.to_thread(store.batch, batch)
                    else:
                        batch = await asyncio.to_thread(store.create_batch)
                count += 1
                if count > FILES:
                    await asyncio.to_thread(store.reject_item, batch, part.filename or "Archivo",
                                            "Se superó el límite por envío")
                    break
                path = Path(folder) / f"{count}.pdf"
                size = 0
                with path.open("wb") as handle:
                    while data := await part.read_chunk(128 * 1024):
                        total += len(data)
                        size += len(data)
                        if total > REQUEST_MIB * MIB:
                            await asyncio.to_thread(store.reject_item, batch, part.filename or "Archivo",
                                                    "Se superó el límite total del envío")
                            break
                        if size <= FILE_MIB * MIB:
                            handle.write(data)
                    if total > REQUEST_MIB * MIB:
                        break
                filename = (part.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
                try:
                    if not filename.lower().endswith(".pdf") or size > FILE_MIB * MIB:
                        raise ValueError("Se requiere un PDF de hasta 50 MiB")
                    values = {key: value for key, value in metadata(fields).items() if value}
                    if count <= len(individual):
                        values.update({k: v for k, v in metadata(individual[count - 1]).items() if v})
                    values["original_name"] = filename
                    if fields.get("source_key"):
                        values["source_key"] = fields["source_key"]
                    if values.get("source_url"):
                        values["source_type"] = "official_public"
                    await asyncio.to_thread(store.add_pdf, batch, path, values)
                except (ValueError, OSError) as exc:
                    await asyncio.to_thread(store.reject_item, batch, filename, str(exc))
        if batch is None:
            csrf(request, fields.get("csrf"))
            raise ValueError("Selecciona al menos un PDF")
        target = f"/batches/{batch}"
        if request.headers.get("Accept") == "application/json":
            return web.json_response({"url": target}, status=202)
        return web.HTTPSeeOther(target)

    async def batches(request):
        current = number(request.query.get("page"))
        rows = await asyncio.to_thread(store.batches, 26, (current - 1) * 25)
        return page(request, "Lotes", views.batch_list(rows[:25], current, len(rows) > 25), "batches")

    async def batch(request):
        data = await asyncio.to_thread(store.batch, int(request.match_info["batch"]))
        content = views.batch_detail(data, request["csrf"])
        if request.path.endswith("/status"):
            rows = content.split('id="batch-items">', 1)[1].split("</tbody>", 1)[0]
            retry = content.split('id="batch-retry">', 1)[1].split("</div>", 1)[0]
            finished = data["completed"] + data["errors"]
            return web.json_response({"rows": rows, "retry": retry, "total": data["total"],
                                      "finished": finished, "summary": f"{data['completed']} preparados · "
                                      f"{data['total'] - finished} en proceso · {data['errors']} con error"})
        return page(request, "Lote", content, "batches")

    async def retry(request):
        form = await request.post()
        csrf(request, form.get("csrf"))
        batch_id = int(request.match_info["batch"])
        data = await asyncio.to_thread(store.batch, batch_id)
        requested = set(form.getall("jobs", []))
        jobs = {item["job_id"] for item in data["items"] if
                item["state"] == "error" and str(item["job_id"]) in requested}
        for job in jobs:
            await asyncio.to_thread(store.retry, job)
        return web.HTTPSeeOther(f"/batches/{batch_id}")

    async def version(request):
        vid = int(request.match_info["version"])
        data = await asyncio.to_thread(store.detail, vid)
        action = request.match_info.get("action")
        if request.method == "POST":
            form = await request.post()
            csrf(request, form.get("csrf"))
            fingerprint = form.get("fingerprint")
            if action == "metadata":
                values = metadata(dict(form))
                if values.get("source_url"):
                    values["source_type"] = "official_public"
                await asyncio.to_thread(store.update_metadata, vid, values, fingerprint)
            else:
                operations = {"publish": store.approve, "return": store.return_to_review, "retire": store.retire}
                if action not in operations:
                    raise web.HTTPNotFound()
                if action == "publish" and (experiment or form.get("verified") != "1"):
                    raise web.HTTPForbidden()
                await asyncio.to_thread(operations[action], vid, form.get("reviewer"), form.get("notes"), fingerprint)
            return web.HTTPSeeOther(f"/versions/{vid}")
        original = Path(data["path"])
        if action == "original":
            return web.FileResponse(original, headers={"Content-Type": "application/pdf",
                                                       "Content-Disposition": 'attachment; filename="documento.pdf"'})
        if action == "pages":
            p = int(request.match_info["page"])
            if p < 1 or p > (data.get("page_count") or 0):
                raise web.HTTPNotFound()
            with TemporaryDirectory(dir=store.root) as folder:
                prefix = Path(folder) / "preview"
                proc = await asyncio.create_subprocess_exec("pdftoppm", "-f", str(p), "-l", str(p),
                      "-scale-to", "1300", "-singlefile", "-png", str(original), str(prefix),
                      stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                try:
                    await asyncio.wait_for(proc.wait(), timeout=12)
                except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
                    if proc.returncode is None:
                        proc.kill()
                    await proc.wait()
                    if isinstance(exc, asyncio.TimeoutError):
                        raise web.HTTPGatewayTimeout() from exc
                    raise
                if proc.returncode:
                    raise web.HTTPNotFound()
                return web.Response(body=prefix.with_suffix(".png").read_bytes(), content_type="image/png")
        extraction = data.get("extraction") or {}
        data["elements"] = extraction.get("elements", []) or data.get("chunks", [])
        tab = request.query.get("tab", "metadata")
        if tab not in {"metadata", "content", "fragments", "versions"}:
            tab = "metadata"
        current = min(number(request.query.get("page")), data.get("page_count") or 1)
        comparison = None
        if tab == "versions" and request.query.get("compare"):
            compare_id = number(request.query["compare"])
            if any(row["id"] == compare_id for row in data["versions"]):
                comparison = await asyncio.to_thread(store.detail, compare_id)
        content = views.version_detail(data, request["csrf"], tab, current, experiment, comparison)
        return page(request, views.title(data), content, "sources")

    app.add_routes([web.get("/", sources), web.get("/static/{name}", static),
                    web.get("/login", login), web.post("/login", login), web.post("/logout", logout),
                    web.get("/upload", upload), web.post("/upload", upload),
                    web.get("/batches", batches), web.get(r"/batches/{batch:\d+}", batch),
                    web.get(r"/batches/{batch:\d+}/status", batch), web.post(r"/batches/{batch:\d+}/retry", retry),
                    web.get(r"/versions/{version:\d+}", version),
                    web.get(r"/versions/{version:\d+}/{action:original}", version),
                    web.get(r"/versions/{version:\d+}/{action:pages}/{page:\d+}", version),
                    web.post(r"/versions/{version:\d+}/{action}", version)])
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=["operational", "experiment"], default="operational")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--port", type=int, default=8767)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Puerto inválido")
    root = args.root or Path("runtime") / f"rag-{args.profile}"
    try:
        app = create_app(Store(root, profile=args.profile), os.environ.get("UPV_RAG_ADMIN_PASSWORD"))
    except ValueError as exc:
        parser.error(str(exc))
    web.run_app(app, host="127.0.0.1", port=args.port, access_log=None, handler_cancellation=True)


if __name__ == "__main__":
    main()
