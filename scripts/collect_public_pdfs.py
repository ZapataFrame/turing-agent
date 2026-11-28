"""Collect selected public UPV PDFs, preserving provenance before corpus review."""

import argparse
from datetime import datetime, timezone
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import ssl
import time
import unicodedata
from urllib.error import HTTPError
from urllib.parse import quote, unquote, urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

HOSTS = {"www.upvictoria.edu.mx", "upvictoria.edu.mx"}
BASE = "https://www.upvictoria.edu.mx"
AGENT = "UPV-Public-PDF-Collector/1.0"
DEFAULT_INCLUDE = (r"mapa|curricul|plan.*estudio|programa.*(estudio|asignatura)|"
                   r"reglamento|calendario|convocatoria|admision|aspirante|"
                   r"titulacion|servicio.social|beca|biblioteca|"
                   r"lineamiento|protocolo|codigo.de.(etica|conducta)")
PERSONAL = re.compile(r"nomina|matricula|expediente|calificacion|lista.*(alumn|aceptad|beneficiar)|"
                      r"resultado.*(admision|examen|beca)|curriculum.vitae|(?:^|[ /_-])cv(?:[ ._-]|$)|"
                      r"padron|pension|jubilad|servidores.publicos|remuneracion|"
                      r"honorarios|sueldos|asistencia|relacion.*beca|realcion.*beca|contrarecibo|oficio.*beca", re.I)


def normalized(text):
    return "".join(c for c in unicodedata.normalize("NFD", unquote(unescape(text))).lower()
                   if unicodedata.category(c) != "Mn")


def safe_url(url):
    p = urlsplit(url)
    if p.scheme not in {"http", "https"} or p.hostname not in HOSTS or p.username or p.password or p.port not in {None, 443, 80}:
        raise ValueError(f"URL fuera de alcance: {url}")
    # WordPress can advertise old HTTP URLs; always request HTTPS.
    return urlunsplit(("https", p.hostname, quote(unquote(p.path), safe="/!$&'()*+,;=:@-._~"), p.query, ""))


def selected(item, include):
    text = normalized(item["title"] + " " + item["source_url"])
    return bool(include.search(text)) and not PERSONAL.search(text)


def parse_ids(value):
    try:
        ids = [int(part) for part in value.split(",")]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("IDs enteros separados por comas") from exc
    if not ids or any(key <= 0 for key in ids) or len(ids) != len(set(ids)):
        raise argparse.ArgumentTypeError("IDs positivos y sin duplicados")
    return set(ids)


def restrict_ids(items, ids):
    if ids is None:
        return items
    missing = ids - {item["id"] for item in items}
    if missing:
        raise ValueError(f"IDs ausentes del inventario: {sorted(missing)}")
    return [item for item in items if item["id"] in ids]


class RedirectPolicy(HTTPRedirectHandler):
    def __init__(self, client):
        self.client = client

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = safe_url(newurl)
        if urlsplit(newurl).scheme != "https":
            raise ValueError("Redirección a HTTP rechazada")
        self.client.allow(target)
        self.client.pause()
        return super().redirect_request(req, fp, code, msg, headers, target)


class Client:
    def __init__(self, delay=1.0, timeout=30, ca_file=None):
        context = ssl.create_default_context()
        if ca_file:
            context.load_verify_locations(cafile=str(ca_file))
        context.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN
        self.delay, self.timeout, self.last = delay, timeout, 0.0
        self.robots = {}
        self.loading_robots = False
        self.opener = build_opener(HTTPSHandler(context=context), RedirectPolicy(self))

    def pause(self):
        time.sleep(max(0, self.delay - (time.monotonic() - self.last)))
        self.last = time.monotonic()

    def allow(self, url):
        host = urlsplit(url).hostname
        if host not in self.robots:
            if self.loading_robots:
                raise ValueError("Redirección de robots a otro host rechazada")
            self.loading_robots = True
            parser = RobotFileParser(f"https://{host}/robots.txt")
            try:
                self.pause()
                request = Request(parser.url, headers={"User-Agent": AGENT})
                with self.opener.open(request, timeout=self.timeout) as response:
                    data = response.read(512_001)
                    if len(data) > 512_000:
                        raise ValueError("robots.txt demasiado grande")
                    parser.parse(data.decode("utf-8", errors="replace").splitlines())
            except HTTPError as exc:
                if exc.code == 404:
                    parser.parse([])
                else:
                    raise
            finally:
                self.loading_robots = False
            self.robots[host] = parser
            rate = parser.request_rate(AGENT)
            self.delay = max(self.delay, parser.crawl_delay(AGENT) or 0,
                             rate.seconds / rate.requests if rate else 0)
        if not self.robots[host].can_fetch(AGENT, url):
            raise ValueError(f"robots.txt impide acceso: {url}")

    def get(self, url, limit):
        url = safe_url(url)
        self.allow(url)
        self.pause()
        with self.opener.open(Request(url, headers={"User-Agent": AGENT}), timeout=self.timeout) as response:
            if int(response.headers.get("Content-Length", 0)) > limit:
                raise ValueError("Content-Length supera límite")
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError("Respuesta supera límite")
            return data, dict(response.headers), response.url


def write_json(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def catalog(client, output):
    items = []
    page = 1
    while True:
        endpoint = BASE + "/wp-json/wp/v2/media?" + urlencode({
            "mime_type": "application/pdf", "per_page": 100, "page": page,
            "_fields": "id,date,modified,title,source_url,link"})
        data, headers, _ = client.get(endpoint, 8_000_000)
        raw = json.loads(data)
        if not isinstance(raw, list):
            raise ValueError("La API no devolvió una lista pública de medios")
        for row in raw:
            items.append({"id": row["id"], "title": unescape(re.sub(r"<[^>]+>", "", row["title"]["rendered"])),
                          "source_url": row["source_url"], "publication_page": row["link"],
                          "attachment_date": row["date"], "attachment_modified": row["modified"],
                          "discovered_from": endpoint, "discovered_at": datetime.now(timezone.utc).isoformat()})
        total_pages = int(next((v for k, v in headers.items() if k.lower() == "x-wp-totalpages"), page))
        print(f"Catálogo: página {page}/{total_pages}; {len(items)} registros", flush=True)
        write_json(output / "catalog.partial.json", items)
        if page >= total_pages:
            break
        page += 1
    write_json(output / "catalog.json", items)
    (output / "catalog.partial.json").unlink(missing_ok=True)
    return items


def local_pdf(output, record):
    # Never trust a manifest path to read outside this collection.
    path = (output / record["local_path"]).resolve()
    if not path.is_relative_to(output.resolve() / "pdfs") or not path.is_file():
        return False
    return hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]


def collect(client, output, items, include, max_pdfs, max_bytes):
    manifest = output / "manifest.jsonl"
    previous = {}
    if manifest.exists():
        for line in manifest.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                previous[row["source_url"]] = row
            except (ValueError, KeyError):
                continue
    hashes = {r["sha256"]: r["local_path"] for r in previous.values() if local_pdf(output, r)}
    counts = {"selected": 0, "downloaded": 0, "reused": 0, "duplicates": 0, "errors": 0}
    (output / "pdfs").mkdir(exist_ok=True)
    with manifest.open("a", encoding="utf-8") as log, (output / "errors.jsonl").open("a", encoding="utf-8") as errors:
        for item in items:
            if not selected(item, include):
                continue
            counts["selected"] += 1
            if item["source_url"] in previous and local_pdf(output, previous[item["source_url"]]):
                counts["reused"] += 1
                continue
            if counts["downloaded"] >= max_pdfs:
                continue
            try:
                data, headers, final_url = client.get(item["source_url"], max_bytes)
                if not data.startswith(b"%PDF-"):
                    raise ValueError("Respuesta sin firma PDF; no se guarda")
                digest = hashlib.sha256(data).hexdigest()
                if digest in hashes:
                    relative = hashes[digest]
                    counts["duplicates"] += 1
                else:
                    name = re.sub(r"[^a-zA-Z0-9._-]+", "-", unquote(urlsplit(final_url).path).rsplit("/", 1)[-1])[:110]
                    relative = f"pdfs/{digest[:16]}-{name}"
                    path = output / relative
                    temp = path.with_suffix(".part")
                    temp.write_bytes(data)
                    temp.replace(path)
                    hashes[digest] = relative
                record = {**item, "schema_version": "1.0", "version": digest,
                          "document_id": f"upv-pdf-{item['id']}-{digest[:12]}",
                          "source_type": "official_public", "publisher": "Universidad Politécnica de Victoria",
                          "retrieved_at": datetime.now(timezone.utc).isoformat(), "final_url": final_url,
                          "sha256": digest, "bytes": len(data), "local_path": relative,
                          "validity": "unknown", "review_status": "review_pending",
                          "usage_rights": "not_verified",
                          "http_last_modified": next((v for k, v in headers.items() if k.lower() == "last-modified"), None)}
                log.write(json.dumps(record, ensure_ascii=False) + "\n")
                log.flush()
                counts["downloaded"] += 1
                print(f"PDF {counts['downloaded']}: {item['title']}", flush=True)
            except (OSError, ValueError) as exc:
                counts["errors"] += 1
                errors.write(json.dumps({"source_url": item["source_url"], "error": str(exc),
                                         "at": datetime.now(timezone.utc).isoformat()}) + "\n")
                errors.flush()
                print(f"ERROR: {item['source_url']}: {exc}", flush=True)
                # Do not continue a large batch when the server rate-limits it.
                if isinstance(exc, HTTPError) and exc.code in {429, 503}:
                    break
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("runtime/pdf-collection"))
    parser.add_argument("--ca-file", type=Path, help="PEM intermedio; se conservan las raíces y la verificación TLS")
    parser.add_argument("--include", default=DEFAULT_INCLUDE, help="Regex sobre título/URL normalizados sin acentos")
    parser.add_argument("--max-pdfs", type=int, default=250, help="Máximo de descargas nuevas por ejecución")
    parser.add_argument("--max-mb", type=int, default=30)
    parser.add_argument("--delay", type=float, default=1.0)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--reuse-catalog", action="store_true", help="Reutiliza el inventario previo; no lo actualiza")
    parser.add_argument("--catalog-only", action="store_true")
    parser.add_argument("--ids", type=parse_ids, help="Limita la descarga a IDs del inventario, separados por comas; conserva los filtros")
    args = parser.parse_args()
    if args.max_pdfs < 1 or args.max_mb < 1 or args.delay < 0.5 or args.timeout <= 0:
        parser.error("Límites positivos; --delay debe ser al menos 0.5 segundos")
    include = re.compile(args.include, re.I)
    args.output.mkdir(parents=True, exist_ok=True)
    client = Client(args.delay, args.timeout, args.ca_file)
    try:
        items = json.loads((args.output / "catalog.json").read_text(encoding="utf-8")) if args.reuse_catalog else catalog(client, args.output)
        result = {"catalog_records": len(items), "selection_pattern": args.include,
                  "at": datetime.now(timezone.utc).isoformat()}
        if not args.catalog_only:
            result.update(collect(client, args.output, restrict_ids(items, args.ids), include, args.max_pdfs, args.max_mb * 1024 * 1024))
        write_json(args.output / "last-run.json", result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if result.get("errors") else 0
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Recolección detenida: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
