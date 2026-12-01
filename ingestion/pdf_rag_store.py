"""Local PDF catalog, resumable jobs and isolated retrieval snapshots."""

import hashlib
import ipaddress
import json
import math
import re
import shutil
import sqlite3
import struct
import tempfile
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from ingestion.index import tokens


SCHEMA = """
CREATE TABLE config (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE sources (id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE);
CREATE TABLE versions (
    id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES sources(id),
    sha256 TEXT NOT NULL, size INTEGER NOT NULL, metadata TEXT NOT NULL,
    state TEXT NOT NULL, page_count INTEGER, extraction TEXT, model TEXT,
    created_at TEXT NOT NULL, UNIQUE(source_id, sha256)
);
CREATE TABLE aliases (
    version_id INTEGER NOT NULL REFERENCES versions(id), url TEXT NOT NULL,
    PRIMARY KEY (version_id, url)
);
CREATE TABLE batches (id INTEGER PRIMARY KEY, created_at TEXT NOT NULL);
CREATE TABLE jobs (
    id INTEGER PRIMARY KEY, version_id INTEGER NOT NULL UNIQUE REFERENCES versions(id),
    status TEXT NOT NULL, stage TEXT NOT NULL, checkpoint TEXT, error TEXT,
    attempts INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL
);
CREATE TABLE items (
    id INTEGER PRIMARY KEY, batch_id INTEGER NOT NULL REFERENCES batches(id),
    name TEXT NOT NULL, version_id INTEGER REFERENCES versions(id),
    job_id INTEGER REFERENCES jobs(id), duplicate INTEGER NOT NULL DEFAULT 0, error TEXT
);
CREATE INDEX items_batch ON items(batch_id);
CREATE TABLE chunks (
    id INTEGER PRIMARY KEY, version_id INTEGER NOT NULL REFERENCES versions(id),
    ordinal INTEGER NOT NULL, page_start INTEGER NOT NULL, page_end INTEGER NOT NULL,
    section TEXT NOT NULL, text TEXT NOT NULL, search_text TEXT NOT NULL,
    text_hash TEXT NOT NULL, details TEXT NOT NULL, UNIQUE(version_id, ordinal)
);
CREATE INDEX chunks_text_hash ON chunks(text_hash);
CREATE TABLE embeddings (
    chunk_id INTEGER PRIMARY KEY REFERENCES chunks(id) ON DELETE CASCADE,
    vector BLOB NOT NULL
);
CREATE TABLE reviews (
    id INTEGER PRIMARY KEY, version_id INTEGER NOT NULL REFERENCES versions(id),
    decision TEXT NOT NULL, reviewer TEXT NOT NULL, notes TEXT NOT NULL,
    fingerprint TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE generations (
    id INTEGER PRIMARY KEY, model TEXT, version_ids TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE VIRTUAL TABLE searchable USING fts5(
    title, section, body, tokenize='unicode61 remove_diacritics 2'
);
PRAGMA user_version = 1;
"""

MAX_PDF_BYTES = 50 * 1024 * 1024
LOCAL_UPLOAD = "local_upload"
PROFILE_STATES = {"experiment": ("ready", "active"), "operational": ("active",)}
PROGRESS_STAGES = {"extracting", "extracted", "chunking", "chunked", "vectorizing"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def _sha(value):
    return hashlib.sha256(value).hexdigest()


def _file_hash(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _row(db, sql, parameters=()):
    result = db.execute(sql, parameters).fetchone()
    if result is None:
        raise KeyError(parameters)
    return dict(result)


def _public_url(url):
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        if (parsed.scheme != "https" or not host or parsed.username or parsed.password
                or any(char.isspace() or ord(char) < 32 or char == "\\" for char in url)):
            return False
        try:
            return ipaddress.ip_address(host).is_global
        except ValueError:
            return "." in host.rstrip(".") and not host.rstrip(".").endswith((".local", ".localhost"))
    except ValueError:
        return False


def _validate_review_metadata(metadata):
    if not all(isinstance(metadata.get(key), str) and metadata[key].strip()
               for key in ("title", "publisher", "source_url")) or not _public_url(metadata["source_url"]):
        raise ValueError("Falta verificar título, entidad publicadora o URL pública")
    if len(metadata["title"]) > 300 or len(metadata["publisher"]) > 200 or len(metadata["source_url"]) > 2048:
        raise ValueError("El título, la entidad o la URL supera el límite de las citas")
    if metadata.get("source_type") == "synthetic_demo":
        records = metadata.get("manifest_provenance")
        if not isinstance(records, list) or not any(
            isinstance(record, dict)
            and record.get("source_type") == "synthetic_demo"
            and record.get("prototype_scope") == "0015-prototype-document-corpus"
            and record.get("sha256") == metadata.get("sha256")
            and all(isinstance(record.get(key), str) and record[key].strip()
                    for key in ("document_id", "version", "source_sha256"))
            for record in records
        ):
            raise ValueError("El prototipo requiere un manifiesto explícito vinculado al hash del PDF")
    elif metadata.get("source_type") != "official_public":
        raise ValueError("La versión necesita una fuente pública oficial o un manifiesto del prototipo")
    try:
        retrieved = datetime.fromisoformat(metadata["retrieved_at"])
        if retrieved.utcoffset() is None:
            raise ValueError("missing timezone")
        if published := metadata.get("published_at"):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
                raise ValueError("invalid date")
            date.fromisoformat(published)
    except (KeyError, ValueError, TypeError) as exc:
        raise ValueError("Indica una fecha de consulta con zona horaria y una fecha de publicación válida") from exc


def _model(model):
    if not isinstance(model, dict) or not all(isinstance(model.get(key), str) and model[key].strip()
                                               for key in ("name", "digest")):
        raise ValueError("El modelo requiere nombre y digest")
    size = model.get("dimension")
    if type(size) is not int or not 1 <= size <= 8192:
        raise ValueError("Dimensión de embeddings inválida")
    return _json(model)


def _vector(vector, size):
    if len(vector) != size or any(type(x) not in (int, float) or not math.isfinite(x) for x in vector):
        raise ValueError("Vector incompatible con la configuración de embeddings")
    norm = math.hypot(*vector)
    if not math.isfinite(norm) or norm <= 1e-12:
        raise ValueError("El vector carece de norma utilizable")
    return tuple(x / norm for x in vector)


def _period_ok(metadata, period, current):
    if current and metadata.get("validity") != "current":
        return False
    if not period:
        return True
    requested = (period,) if isinstance(period, (str, int)) else period
    observed = metadata.get("period", "") or ""
    exact_years = {int(value) for value in re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", observed)}
    for first, last in re.findall(r"(?<!\d)((?:19|20)\d{2})\s*[-–—/]\s*((?:19|20)\d{2})(?!\d)", observed):
        if int(first) <= int(last) <= int(first) + 10:
            exact_years.update(range(int(first), int(last) + 1))
    return all(
        int(value) in exact_years if re.fullmatch(r"(?:19|20)\d{2}", str(value))
        else " ".join(tokens(str(value))) == " ".join(tokens(observed))
        for value in requested
    )


class Store:
    def __init__(self, root, profile="operational"):
        if profile not in PROFILE_STATES:
            raise ValueError("Perfil de catálogo desconocido")
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.originals = self.root / "originals"
        self.originals.mkdir(exist_ok=True)
        self.database = self.root / "catalog.sqlite3"
        self.profile = profile
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                for statement in SCHEMA.split(";"):
                    if statement.strip():
                        db.execute(statement)
                db.execute("INSERT INTO config VALUES ('profile',?)", (profile,))
                db.execute("INSERT INTO generations (id,model,version_ids,created_at) VALUES (0,NULL,'[]',?)",
                           (_now(),))
            elif version != 1:
                raise ValueError(f"Versión de catálogo desconocida: {version}")
            if _row(db, "SELECT value FROM config WHERE key='profile'")["value"] != profile:
                raise ValueError("La carpeta de catálogo pertenece a otro perfil")

    @contextmanager
    def _connect(self, transaction=None):
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            if transaction:
                db.execute("BEGIN IMMEDIATE" if transaction == "write" else "BEGIN")
            with db:
                yield db
        finally:
            db.close()

    def _original(self, digest):
        return self.originals / f"{digest}.pdf"

    def create_batch(self):
        with self._connect("write") as db:
            return db.execute("INSERT INTO batches(created_at) VALUES (?)", (_now(),)).lastrowid

    def add_pdf(self, batch_id, path, metadata):
        """Register a local file and preserve identical bytes under a single hash."""
        path = Path(path)
        metadata = dict(metadata)
        name = str(metadata.get("original_name") or path.name)[:255]
        metadata["original_name"] = name
        metadata.setdefault("title", Path(name).stem)
        metadata.setdefault("validity", "unknown")
        metadata.setdefault("period", "")
        metadata.setdefault("retrieved_at", _now())
        if metadata["validity"] not in ("unknown", "current", "historical"):
            raise ValueError("Vigencia no reconocida")
        url = metadata.get("source_url", "") or ""
        if url and (not isinstance(url, str) or not _public_url(url)):
            raise ValueError("La URL de procedencia debe ser pública y HTTPS")
        size = 0
        hasher = hashlib.sha256()
        with tempfile.NamedTemporaryFile(dir=self.originals, delete=False) as temporary:
            copy = Path(temporary.name)
            try:
                with path.open("rb") as source:
                    block = source.read(1024 * 1024)
                    if not block.startswith(b"%PDF-"):
                        raise ValueError("El archivo no tiene firma PDF")
                    while block:
                        size += len(block)
                        if size > MAX_PDF_BYTES:
                            raise ValueError("El archivo supera el límite de 50 MiB")
                        hasher.update(block)
                        temporary.write(block)
                        block = source.read(1024 * 1024)
                temporary.close()
                digest = hasher.hexdigest()
                expected = metadata.get("sha256")
                if expected is not None and expected != digest:
                    raise ValueError("El SHA-256 del PDF difiere del manifiesto")
                original = self._original(digest)
                if not original.is_file():
                    copy.replace(original)
                elif _file_hash(original) != digest:
                    raise ValueError("El original del catálogo está dañado")
            finally:
                temporary.close()
                copy.unlink(missing_ok=True)
        separate = metadata.pop("separate_source", False)
        source_key = metadata.get("source_key")
        local = metadata.get("source_type") == LOCAL_UPLOAD
        key = source_key or (_sha(f"{url}\n{digest}".encode()) if separate else url or digest)
        if not isinstance(key, str) or not key.strip() or len(key) > 2048:
            raise ValueError("Identificador de fuente inválido")
        with self._connect("write") as db:
            _row(db, "SELECT id FROM batches WHERE id=?", (batch_id,))
            if local and not source_key:
                match = db.execute(
                    "SELECT s.key FROM versions v JOIN sources s ON s.id=v.source_id"
                    " WHERE v.sha256=? ORDER BY (v.state='active') DESC,"
                    " (json_extract(v.metadata,'$.source_type')='official_public') DESC, v.id DESC LIMIT 1",
                    (digest,),
                ).fetchone()
                if match:
                    key = match["key"]
            linked = None
            if self.profile == "operational" and not source_key and metadata.get("manifest_provenance") and url:
                linked = db.execute(
                    "SELECT v.*,s.key FROM versions v JOIN sources s ON s.id=v.source_id"
                    " WHERE v.sha256=? AND v.state IN ('queued','ready','error')"
                    " AND json_extract(v.metadata,'$.source_type')=? ORDER BY v.id DESC LIMIT 1",
                    (digest, LOCAL_UPLOAD),
                ).fetchone()
                if linked:
                    _validate_review_metadata(metadata)
                    key = linked["key"]
                    previous = json.loads(linked["metadata"])
                    metadata = metadata | {field: previous[field] for field in ("topic", "period", "original_name")
                                           if previous.get(field)}
            db.execute("INSERT INTO sources(key) VALUES (?) ON CONFLICT(key) DO NOTHING", (key,))
            source_id = _row(db, "SELECT id FROM sources WHERE key=?", (key,))["id"]
            existing = db.execute("SELECT id FROM versions WHERE source_id=? AND sha256=?",
                                  (source_id, digest)).fetchone()
            if existing is not None:
                version_id = existing["id"]
                job_id = _row(db, "SELECT id FROM jobs WHERE version_id=?", (version_id,))["id"]
                if linked is not None:
                    db.execute("UPDATE versions SET state='queued',metadata=?,model=NULL WHERE id=?",
                               (_json(metadata), version_id))
                    db.execute("UPDATE jobs SET status='queued',stage='queued',checkpoint=NULL,error=NULL,"
                               " updated_at=? WHERE id=?", (_now(), job_id))
            else:
                version_id = db.execute(
                    "INSERT INTO versions(source_id,sha256,size,metadata,state,created_at)"
                    " VALUES (?,?,?,?,'queued',?)", (source_id, digest, size, _json(metadata), _now())
                ).lastrowid
                job_id = db.execute(
                    "INSERT INTO jobs(version_id,status,stage,updated_at) VALUES (?,'queued','queued',?)",
                    (version_id, _now())
                ).lastrowid
            urls = [url, *metadata.get("aliases", [])]
            for alias in sorted({entry for entry in urls if isinstance(entry, str) and _public_url(entry)}):
                db.execute("INSERT OR IGNORE INTO aliases VALUES (?,?)", (version_id, alias))
            item_id = db.execute(
                "INSERT INTO items(batch_id,name,version_id,job_id,duplicate) VALUES (?,?,?,?,?)",
                (batch_id, name, version_id, job_id, int(existing is not None))
            ).lastrowid
            return self._item(db, item_id)

    def reject_item(self, batch_id, name, error):
        with self._connect("write") as db:
            item_id = db.execute("INSERT INTO items(batch_id,name,error) VALUES (?,?,?)",
                                 (batch_id, str(name)[:255], str(error)[:1000])).lastrowid
            return self._item(db, item_id)

    def _item(self, db, item_id):
        item = _row(db, "SELECT i.*,COALESCE(v.state,'error') state,"
                    " COALESCE(i.error,j.error) job_error FROM items i"
                    " LEFT JOIN versions v ON i.version_id=v.id LEFT JOIN jobs j ON i.job_id=j.id"
                    " WHERE i.id=?", (item_id,))
        item["error"] = item.pop("job_error")
        item["duplicate"] = bool(item["duplicate"])
        return item

    def batch(self, batch_id):
        with self._connect("read") as db:
            row = _row(db, "SELECT * FROM batches WHERE id=?", (batch_id,))
            row["items"] = [self._item(db, item["id"]) for item in db.execute(
                "SELECT id FROM items WHERE batch_id=? ORDER BY id", (batch_id,))]
            return row | self._summary(row["items"])

    @staticmethod
    def _summary(items):
        available = sum(item["state"] == "active" for item in items)
        disabled = sum(item["state"] in ("ready", "retired") for item in items)
        completed = available + disabled
        errors = sum(item["state"] == "error" for item in items)
        total = len(items)
        state = "processing" if completed + errors < total else ("completed" if total else "empty")
        return {"state": state, "total": total, "completed": completed, "errors": errors,
                "available": available, "disabled": disabled}

    def batches(self, limit=25, offset=0):
        with self._connect("read") as db:
            rows = db.execute("SELECT * FROM batches ORDER BY id DESC LIMIT ? OFFSET ?",
                              (max(1, min(limit, 100)), max(0, offset)))
            return [dict(row) | self._summary([
                {"state": item[0]} for item in db.execute(
                    "SELECT COALESCE(v.state,'error') FROM items i LEFT JOIN versions v ON v.id=i.version_id"
                    " WHERE i.batch_id=?", (row["id"],))]) for row in rows]

    def claim(self, priority=()):
        with self._connect("write") as db:
            preferred = " OR ".join("v.sha256 LIKE ?" for _ in priority)
            order = f"CASE WHEN {preferred} THEN 0 ELSE 1 END, " if priority else ""
            row = db.execute(
                "SELECT j.*, v.sha256, v.metadata FROM jobs j JOIN versions v ON v.id = j.version_id"
                f" WHERE j.status='queued' ORDER BY {order}j.id LIMIT 1",
                tuple(f"{prefix}%" for prefix in priority),
            ).fetchone()
            if row is None:
                return None
            db.execute("UPDATE jobs SET status='running', attempts=attempts+1, updated_at=? WHERE id=?",
                       (_now(), row["id"]))
            db.execute("UPDATE versions SET state=? WHERE id=?",
                       (row["stage"] if row["stage"] != "queued" else "extracting", row["version_id"]))
            job = dict(row)
            job["attempts"] += 1
            job["metadata"] = json.loads(job["metadata"])
            job["checkpoint"] = json.loads(job["checkpoint"]) if job["checkpoint"] else None
            job["path"] = str(self._original(job["sha256"]))
            return job

    def _running(self, db, job_id):
        job = _row(db, "SELECT * FROM jobs WHERE id=?", (job_id,))
        if job["status"] != "running":
            raise ValueError("La tarea no está en ejecución")
        return job

    def set_stage(self, job_id, stage, checkpoint=None):
        if stage not in PROGRESS_STAGES:
            raise ValueError("Etapa de trabajo inválida")
        with self._connect("write") as db:
            job = self._running(db, job_id)
            saved = _json(checkpoint) if checkpoint is not None else job["checkpoint"]
            db.execute("UPDATE jobs SET stage=?,checkpoint=?,updated_at=? WHERE id=?",
                       (stage, saved, _now(), job_id))
            db.execute("UPDATE versions SET state=? WHERE id=?", (stage, job["version_id"]))

    def fail(self, job_id, error):
        with self._connect("write") as db:
            job = self._running(db, job_id)
            db.execute("UPDATE jobs SET status='error',error=?,updated_at=? WHERE id=?",
                       (str(error)[:1000], _now(), job_id))
            db.execute("UPDATE versions SET state='error' WHERE id=?", (job["version_id"],))

    def retry(self, job_id):
        with self._connect("write") as db:
            job = _row(db, "SELECT * FROM jobs WHERE id=?", (job_id,))
            if job["status"] != "error":
                raise ValueError("Solo se pueden reintentar tareas fallidas")
            db.execute("UPDATE jobs SET status='queued',error=NULL,updated_at=? WHERE id=?", (_now(), job_id))
            db.execute("UPDATE versions SET state='queued' WHERE id=?", (job["version_id"],))

    def recover(self):
        """Call at startup while holding the single worker lock."""
        with self._connect("write") as db:
            db.execute("UPDATE versions SET state='queued' WHERE id IN (SELECT version_id FROM jobs WHERE status='running')")
            return db.execute("UPDATE jobs SET status='queued',updated_at=? WHERE status='running'", (_now(),)).rowcount

    def finish(self, job_id, chunks, model, *, page_count=None, extraction=None, auto_publish=False):
        config = _model(model)
        if not chunks:
            raise ValueError("El PDF no contiene fragmentos consultables")
        prepared = []
        for chunk in chunks:
            first = chunk["page_start"]
            last = chunk["page_end"]
            if (type(first) is not int or type(last) is not int or first < 1 or last < first
                    or (page_count is not None and last > page_count)):
                raise ValueError("Localizador de páginas inválido")
            body = chunk["text"]
            search_text = chunk["search_text"]
            if not body.strip() or not search_text.strip():
                raise ValueError("Fragmento vacío")
            size = model["dimension"]
            vector = struct.pack(f"<{size}f", *_vector(chunk["vector"], size))
            details = {key: value for key, value in chunk.items()
                       if key not in {"vector", "text", "search_text", "page_start", "page_end", "section"}}
            prepared.append((first, last, chunk["section"], body, search_text,
                             _sha(search_text.encode()), _json(details), vector))
        with self._connect("write") as db:
            job = self._running(db, job_id)
            version_id = job["version_id"]
            db.execute("DELETE FROM chunks WHERE version_id=?", (version_id,))
            for ordinal, data in enumerate(prepared):
                chunk_id = db.execute(
                    "INSERT INTO chunks(version_id,ordinal,page_start,page_end,section,text,search_text,text_hash,details)"
                    " VALUES (?,?,?,?,?,?,?,?,?)", (version_id, ordinal, *data[:-1])
                ).lastrowid
                db.execute("INSERT INTO embeddings VALUES (?,?)", (chunk_id, data[-1]))
            db.execute("UPDATE jobs SET status='done',stage='ready',checkpoint=NULL,error=NULL,updated_at=? WHERE id=?",
                       (_now(), job_id))
            db.execute("UPDATE versions SET state='ready',page_count=?,extraction=?,model=? WHERE id=?",
                       (page_count or max(row[1] for row in prepared), _json(extraction), config, version_id))
            if self.profile == "experiment":
                self._refresh(db)
            elif auto_publish:
                version = _row(db, "SELECT * FROM versions WHERE id=?", (version_id,))
                extraction = extraction or {}
                try:
                    if extraction.get("status") != "success" or extraction.get("missing_pages"):
                        raise ValueError("Extracción incompleta. Corrige el PDF o reintenta la ingesta.")
                    if json.loads(version["metadata"]).get("source_type") == LOCAL_UPLOAD:
                        return None
                    self._publish(db, version, "Sistema de ingesta", "Publicación automática tras procesar el PDF.",
                                  self._fingerprint(db, version))
                except (OSError, ValueError) as error:
                    db.execute("UPDATE jobs SET status='error',stage='ready',error=? WHERE id=?",
                               (str(error)[:1000], job_id))
                    db.execute("UPDATE versions SET state='error' WHERE id=?", (version_id,))
                    return False
                return True

    def embedding_cache(self, model, texts):
        config = _model(model)
        data = {}
        with self._connect("read") as db:
            for value in set(texts):
                cached = db.execute("SELECT e.vector FROM chunks c JOIN versions v ON v.id=c.version_id"
                                    " JOIN embeddings e ON e.chunk_id=c.id"
                                    " WHERE c.text_hash=? AND c.search_text=? AND v.model=? LIMIT 1",
                                    (_sha(value.encode()), value, config)).fetchone()
                if cached:
                    data[value] = list(struct.unpack(f"<{model['dimension']}f", cached[0]))
        return data

    def _basic(self, db, row):
        data = dict(row)
        metadata = json.loads(data["metadata"])
        # Canonical fields take precedence over metadata from batch uploads.
        model = json.loads(data["model"]) if data.get("model") else None
        data = metadata | data | {"metadata": metadata, "model": model}
        data["title"] = metadata.get("title", data["sha256"])
        data["job_id"] = _row(db, "SELECT id FROM jobs WHERE version_id=?", (data["id"],))["id"]
        return data

    def sources(self, query="", state="", limit=50, offset=0, *, topic=""):
        filters, parameters = [], []
        if query:
            filters.append("(instr(lower(v.metadata),lower(?)) > 0 OR EXISTS"
                           " (SELECT 1 FROM aliases a WHERE a.version_id=v.id AND instr(lower(a.url),lower(?)) > 0))")
            parameters.extend([query, query])
        if state:
            states = (state,) if isinstance(state, str) else state
            filters.append("v.state IN (" + ",".join("?" for _ in states) + ")")
            parameters.extend(states)
        if topic:
            filters.append("instr(lower(json_extract(v.metadata, '$.topic')),lower(?)) > 0")
            parameters.append(topic)
        where = " WHERE " + " AND ".join(filters) if filters else ""
        sql = ("SELECT v.*,s.key source_key FROM versions v JOIN sources s ON v.source_id=s.id"
               + where + " ORDER BY v.id DESC LIMIT ? OFFSET ?")
        with self._connect("read") as db:
            return [self._basic(db, row) for row in db.execute(
                sql, (*parameters, max(1, min(limit, 100)), max(0, offset)))]

    def _fingerprint(self, db, version):
        content = [dict(row) for row in db.execute(
            "SELECT ordinal,page_start,page_end,section,text,search_text,details"
            " FROM chunks WHERE version_id=? ORDER BY ordinal", (version["id"],))]
        return _sha(_json([version["sha256"], version["metadata"], version["model"],
                           version["extraction"], content]).encode())

    def published_original(self, version_id):
        """Return only a currently active original, without exposing catalog paths."""
        with self._connect("read") as db:
            row = db.execute("SELECT sha256 FROM versions WHERE id=? AND state='active'", (version_id,)).fetchone()
        if row is None:
            return None
        path = self._original(row["sha256"]).resolve()
        return path if path.is_relative_to(self.originals.resolve()) and path.is_file() else None

    def detail(self, version_id):
        with self._connect("read") as db:
            version = _row(db, "SELECT v.*,s.key source_key FROM versions v JOIN sources s ON s.id=v.source_id"
                           " WHERE v.id=?", (version_id,))
            data = self._basic(db, version)
            data["fingerprint"] = self._fingerprint(db, version)
            data["path"] = str(self._original(data["sha256"]))
            data["extraction"] = json.loads(version["extraction"]) if version["extraction"] else None
            data["aliases"] = [row[0] for row in db.execute(
                "SELECT url FROM aliases WHERE version_id=? ORDER BY url", (version_id,))]
            data["chunks"] = [dict(row) | {"details": json.loads(row["details"])}
                              for row in db.execute("SELECT * FROM chunks WHERE version_id=? ORDER BY ordinal", (version_id,))]
            data["versions"] = [self._basic(db, row) for row in db.execute(
                "SELECT v.*,s.key source_key FROM versions v JOIN sources s ON s.id=v.source_id"
                " WHERE v.source_id=? ORDER BY v.id DESC", (version["source_id"],))]
            data["reviews"] = [dict(row) for row in db.execute(
                "SELECT * FROM reviews WHERE version_id=? ORDER BY id DESC", (version_id,))]
            return data

    def _checked_version(self, db, version_id, fingerprint):
        version = _row(db, "SELECT * FROM versions WHERE id=?", (version_id,))
        if not fingerprint or self._fingerprint(db, version) != fingerprint:
            raise ValueError("La versión cambió. Vuelve a cargar los datos")
        return version

    def update_metadata(self, version_id, metadata, fingerprint):
        allowed = {"title", "source_url", "publisher", "period", "validity", "source_type",
                   "published_at", "retrieved_at", "topic"}
        if set(metadata) - allowed:
            raise ValueError("Los metadatos incluyen campos que no se pueden editar")
        with self._connect("write") as db:
            version = self._checked_version(db, version_id, fingerprint)
            if version["state"] not in {"ready", "error", "queued", "active"}:
                raise ValueError("Espera a que termine el trabajo de procesamiento para editar la fuente")
            previous = json.loads(version["metadata"])
            updated = previous | metadata
            url = updated.get("source_url")
            if url and (not isinstance(url, str) or not _public_url(url)):
                raise ValueError("La URL de procedencia debe ser pública y HTTPS")
            if updated.get("validity") not in ("unknown", "current", "historical"):
                raise ValueError("Vigencia no reconocida")
            if url:
                db.execute("INSERT OR IGNORE INTO aliases VALUES (?,?)", (version_id, url))
            if previous == updated:
                return
            if set(metadata) <= {"topic"}:
                db.execute("UPDATE versions SET metadata=? WHERE id=?", (_json(updated), version_id))
                return
            if version["state"] == "active":
                _validate_review_metadata(updated)
            db.execute("UPDATE versions SET metadata=?,state='queued',model=NULL WHERE id=?",
                       (_json(updated), version_id))
            db.execute("UPDATE jobs SET status='queued',stage='queued',checkpoint=NULL,error=NULL,"
                       " updated_at=? WHERE version_id=?", (_now(), version_id))
            if self.profile == "experiment" or version["state"] == "active":
                self._refresh(db)

    def _record_review(self, db, version_id, decision, reviewer, notes, fingerprint):
        if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 255:
            raise ValueError("Identifica a la persona revisora")
        if not isinstance(notes, str) or not notes.strip() or len(notes) > 4000:
            raise ValueError("Registra una nota de revisión")
        db.execute(
            "INSERT INTO reviews(version_id,decision,reviewer,notes,fingerprint,created_at) VALUES (?,?,?,?,?,?)",
            (version_id, decision, reviewer.strip(), notes.strip(), fingerprint, _now())
        )

    def approve(self, version_id, reviewer, notes, fingerprint):
        if self.profile != "operational":
            raise ValueError("Solo se publica desde el perfil operativo")
        with self._connect("write") as db:
            version = self._checked_version(db, version_id, fingerprint)
            if version["state"] != "ready" or not version["model"]:
                raise ValueError("La versión todavía no está lista para revisión")
            self._publish(db, version, reviewer, notes, fingerprint)

    def _publish(self, db, version, reviewer, notes, fingerprint):
        version_id = version["id"]
        metadata = json.loads(version["metadata"])
        _validate_review_metadata(metadata)
        if _file_hash(self._original(version["sha256"])) != version["sha256"]:
            raise ValueError("El original cambió después de la ingesta")
        other_models = {row[0] for row in db.execute(
            "SELECT model FROM versions WHERE state='active' AND source_id!=?", (version["source_id"],))}
        if other_models - {version["model"]}:
            raise ValueError("La configuración de embeddings difiere del índice activo")
        self._record_review(db, version_id, "approved", reviewer, notes, fingerprint)
        db.execute("UPDATE versions SET state='retired' WHERE source_id=? AND state='active'",
                   (version["source_id"],))
        db.execute("UPDATE versions SET state='active' WHERE id=?", (version_id,))
        self._refresh(db)

    def return_to_review(self, version_id, reviewer, notes, fingerprint):
        with self._connect("write") as db:
            version = self._checked_version(db, version_id, fingerprint)
            if version["state"] not in {"active", "ready"}:
                raise ValueError("La versión no se puede devolver a revisión")
            self._record_review(db, version_id, "review_required", reviewer, notes, fingerprint)
            if version["state"] == "active":
                db.execute("UPDATE versions SET state='ready' WHERE id=?", (version_id,))
                self._refresh(db)

    def retire(self, version_id, reviewer, notes, fingerprint):
        with self._connect("write") as db:
            version = self._checked_version(db, version_id, fingerprint)
            if version["state"] not in {"active", "ready"}:
                raise ValueError("La versión no se puede retirar")
            self._record_review(db, version_id, "retired", reviewer, notes, fingerprint)
            db.execute("UPDATE versions SET state='retired' WHERE id=?", (version_id,))
            self._refresh(db)

    def _versions(self, db):
        states = PROFILE_STATES[self.profile]
        marks = ",".join("?" for _ in states)
        return list(db.execute(f"SELECT * FROM versions WHERE state IN ({marks}) ORDER BY id", states))

    def _refresh(self, db):
        versions = self._versions(db)
        db.execute("DELETE FROM searchable")
        for version in versions:
            md = json.loads(version["metadata"])
            title = f"{md.get('title', '')} {md.get('period') or ''}"
            db.execute("INSERT INTO searchable(rowid,title,section,body)"
                       " SELECT id,?,section,search_text FROM chunks WHERE version_id=?", (title, version["id"]))
        models = {version["model"] for version in versions}
        db.execute("INSERT INTO generations(model,version_ids,created_at) VALUES (?,?,?)",
                   (next(iter(models)) if len(models) == 1 else None,
                    _json([version["id"] for version in versions]), _now()))

    def current_generation(self):
        with self._connect() as db:
            return _row(db, "SELECT id FROM generations ORDER BY id DESC LIMIT 1")["id"]

    def active_model(self):
        with self._connect() as db:
            model = _row(db, "SELECT model FROM generations ORDER BY id DESC LIMIT 1")["model"]
            return json.loads(model) if model else None

    def eligible(self, version_ids, generation=None):
        with self._connect("read") as db:
            snapshot = _row(db, "SELECT id,version_ids FROM generations ORDER BY id DESC LIMIT 1")
            return ((generation is None or generation == snapshot["id"]) and
                    set(version_ids).issubset(json.loads(snapshot["version_ids"])))

    def document_passages(self, predicate, period=None, current=False):
        """Read ordered passages of explicitly selected active documents in one snapshot."""
        with self._connect("read") as db:
            generation = _row(db, "SELECT id FROM generations ORDER BY id DESC LIMIT 1")["id"]
            hits = []
            for version in self._versions(db):
                metadata = json.loads(version["metadata"])
                if not _period_ok(metadata, period, current) or not predicate(metadata):
                    continue
                version = dict(version) | {"metadata": metadata}
                for chunk in db.execute("SELECT * FROM chunks WHERE version_id=? ORDER BY ordinal", (version["id"],)):
                    hits.append(self._hit(dict(chunk), version))
            return {"generation": generation, "hits": hits}

    def search(self, question, vector=None, model=None, limit=5, period=None, current=False, mode="hybrid",
               *, keywords=None, passage_priority=None, neighbor_filter=None, one_per_version=False):
        """Fuse BM25 and cosine ranks, with optional passage eligibility and priority."""
        if mode not in ("hybrid", "lexical", "vector") or not 1 <= limit <= 20:
            raise ValueError("Configuración de búsqueda inválida")
        config = _model(model) if model is not None else None
        query_vector = _vector(vector, model["dimension"]) if vector is not None and model else None
        terms = sorted(set(tokens(question) if keywords is None else keywords))[:80]
        query = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms)
        with self._connect("read") as db:
            generation = _row(db, "SELECT id,model FROM generations ORDER BY id DESC LIMIT 1")
            versions = {}
            for version in self._versions(db):
                metadata = json.loads(version["metadata"])
                if _period_ok(metadata, period, current):
                    versions[version["id"]] = dict(version) | {"metadata": metadata}
            # Temporary table avoids a per-statement limit for large catalogues.
            db.execute("CREATE TEMP TABLE eligible_versions(id INTEGER PRIMARY KEY)")
            db.executemany("INSERT INTO eligible_versions VALUES (?)", ((vid,) for vid in versions))
            lexical = []
            if query and mode != "vector":
                candidate_limit = 120 if passage_priority is not None else 20
                lexical = [row[0] for row in db.execute(
                    "SELECT c.id FROM searchable JOIN chunks c ON c.id=searchable.rowid"
                    " JOIN eligible_versions ev ON ev.id=c.version_id"
                    " WHERE searchable MATCH ? ORDER BY bm25(searchable,2.0,1.5,1.0),c.id LIMIT ?",
                    (query, candidate_limit))]
            semantic = []
            using_vectors = query_vector is not None and config == generation["model"] and mode != "lexical"
            if using_vectors:
                scored = db.execute(
                    "SELECT c.id,e.vector FROM embeddings e JOIN chunks c ON c.id=e.chunk_id"
                    " JOIN eligible_versions ev ON ev.id=c.version_id ORDER BY c.id")
                semantic = _nearest(scored, query_vector)
            if mode == "vector" and not using_vectors:
                raise ValueError("La búsqueda vectorial necesita la configuración de la generación activa")
            method = mode if using_vectors else "lexical"
            ranked = {}
            for order in (lexical, semantic):
                for rank, chunk_id in enumerate(order, 1):
                    ranked[chunk_id] = ranked.get(chunk_id, 0) + 1 / (60 + rank)
            if not ranked:
                return {"generation": generation["id"], "mode": method, "hits": []}
            placeholder = ",".join("?" for _ in ranked)
            candidates = []
            for row in db.execute(f"SELECT * FROM chunks WHERE id IN ({placeholder})", tuple(ranked)):
                chunk = dict(row)
                metadata = versions[chunk["version_id"]]["metadata"]
                priority = passage_priority(chunk, metadata) if passage_priority is not None else ()
                if priority is not None:
                    candidates.append((priority, ranked[chunk["id"]], -chunk["id"], chunk))
            hits, seen, selected_versions, remaining = [], set(), set(), 9000
            for _, score, _, chunk in sorted(candidates, key=lambda candidate: candidate[:3], reverse=True):
                version = versions[chunk["version_id"]]
                identity = (version["sha256"], chunk["page_start"], chunk["page_end"], chunk["text"])
                if (identity in seen or len(chunk["text"]) > remaining
                        or (one_per_version and version["id"] in selected_versions)):
                    continue
                remaining -= len(chunk["text"])
                seen.add(identity)
                selected_versions.add(version["id"])
                hits.append(self._hit(chunk, version) | {"rank": len(hits) + 1, "score": score})
                if len(hits) >= limit:
                    break
            if neighbor_filter is not None:
                hits.extend(self._neighbor_hits(db, hits, versions, neighbor_filter))
            return {"generation": generation["id"], "mode": method, "hits": hits}

    @staticmethod
    def _hit(chunk, version):
        metadata = version["metadata"]
        return chunk | {
            "chunk_id": chunk["id"], "title": metadata.get("title", ""),
            "source_url": metadata.get("source_url"), "metadata": metadata,
            "source_id": version["source_id"], "sha256": version["sha256"],
            "model": json.loads(version["model"]),
        }

    def _neighbor_hits(self, db, anchors, versions, neighbor_filter):
        seen = {hit["chunk_id"] for hit in anchors}
        for anchor in anchors[:2]:
            rows = db.execute(
                "SELECT * FROM chunks WHERE version_id=? AND ordinal IN (?,?) ORDER BY ordinal DESC",
                (anchor["version_id"], anchor["ordinal"] - 1, anchor["ordinal"] + 1),
            )
            for row in rows:
                if (row["id"] in seen or row["page_start"] > anchor["page_end"] + 1
                        or row["page_end"] < anchor["page_start"] - 1):
                    continue
                neighbor = dict(row)
                if neighbor_filter(anchor, neighbor):
                    seen.add(row["id"])
                    yield self._hit(neighbor, versions[anchor["version_id"]]) | {"neighbor_of": anchor["chunk_id"]}
                    break

    def backup(self, destination):
        """Capture a DB snapshot and its immutable source PDF files."""
        destination = Path(destination).resolve()
        if destination == self.root or destination.exists():
            raise ValueError("El destino de respaldo debe ser un directorio nuevo")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
            staging = Path(temporary) / "catalog"
            staging.mkdir()
            originals = staging / "originals"
            originals.mkdir()
            backup_db = staging / self.database.name
            with self._connect() as source:
                target = sqlite3.connect(backup_db)
                try:
                    source.backup(target)
                    hashes = [row[0] for row in target.execute("SELECT DISTINCT sha256 FROM versions ORDER BY sha256")]
                    if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or list(
                            target.execute("PRAGMA foreign_key_check")):
                        raise ValueError("El respaldo no supera la comprobación de integridad")
                finally:
                    target.close()
            for digest in hashes:
                name = self._original(digest).name
                target_file = originals / name
                shutil.copyfile(self._original(digest), target_file)
                if _file_hash(target_file) != digest:
                    raise ValueError("El original del respaldo no coincide con su SHA-256")
            (staging / "backup.json").write_text(_json({
                "profile": self.profile, "database": _file_hash(backup_db),
                "version_hashes": hashes, "created_at": _now(),
            }) + "\n", encoding="utf-8")
            staging.rename(destination)
        return destination


def _nearest(rows, query):
    """Exact cosine over pre-normalized vectors, in bounded-size batches."""
    from heapq import nlargest
    from itertools import islice
    from operator import itemgetter

    try:
        import numpy as np
    except ImportError:
        np = None

    def dot_products():
        size = len(query)
        if np is None:
            for row in rows:
                yield math.sumprod(query, struct.unpack(f"<{size}f", row["vector"])), -row["id"]
            return
        q = np.array(query, dtype=np.float32)
        while batch := list(islice(rows, 1024)):
            matrix = np.frombuffer(b"".join(row["vector"] for row in batch), dtype="<f4").reshape(len(batch), size)
            for row, score in zip(batch, matrix @ q):
                yield float(score), -row["id"]

    return [-negative_id for _, negative_id in nlargest(20, dot_products(), key=itemgetter(0, 1))]
