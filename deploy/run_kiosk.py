"""Start and supervise the local UPV kiosk and its prepared dependencies."""

import argparse
from getpass import getpass
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from dataclasses import asdict
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from pathlib import Path

from apps.backend.server import Config
from apps.backend.local_http import loopback_origin
from ingestion.pdf_rag_ingest import MODEL
from scripts.check_m1_artifacts import ROOT, read_json


class Service:
    def __init__(self, name, argv, *, env=None):
        self.name = name
        self.argv = argv
        self.env = env
        self.process = None
        self.failures = 0
        self.started = 0

    def start(self):
        self.process = subprocess.Popen(self.argv, cwd=ROOT, env=self.env,
                                        stdin=subprocess.DEVNULL)
        self.started = time.monotonic()
        print(f"{self.name}: iniciado (PID {self.process.pid})", flush=True)

    def check(self):
        code = self.process.poll()
        if code is None:
            return
        if time.monotonic() - self.started >= 60:
            self.failures = 0
        self.failures += 1
        if self.failures > 3:
            raise RuntimeError(f"{self.name}: demasiadas salidas consecutivas (última: {code})")
        print(f"{self.name}: salió con {code}; reiniciando", flush=True)
        self.start()

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()


def unused(port):
    with socket.socket() as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) != 0


PRESENTATION = (
    "stt_url", "tts_command", "tts_voice", "piper_python", "piper_model",
    "voice_name", "voice_choices", "avatar_file", "avatar_name", "avatar_choices", "avatar_attribution",
)


def load_config(explicit, runtime):
    saved = explicit or runtime / "kiosk.json"
    if explicit is not None or saved.is_file():
        return Config(**read_json(saved.resolve()))
    preview = runtime / "kiosk-preview.json"
    presentation = read_json(preview) if preview.is_file() else {}
    return Config(pdf_rag_root="runtime/rag-operational", top_k=5,
                  **{key: presentation[key] for key in PRESENTATION if key in presentation})


def admin_environment(runtime, setup):
    environment = os.environ.copy()
    credential = runtime / "admin-password"
    if setup:
        password = getpass("Contraseña de administrador (mínimo 12 caracteres): ")
        if not 12 <= len(password) <= 1024 or password != getpass("Repite la contraseña: "):
            raise ValueError("Las contraseñas deben coincidir y tener entre 12 y 1024 caracteres.")
        try:
            descriptor = os.open(credential, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError as exc:
            raise ValueError("Ya existe runtime/admin-password. Puedes usar UPV_RAG_ADMIN_PASSWORD para esta sesión.") from exc
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(password)
        environment["UPV_RAG_ADMIN_PASSWORD"] = password
    elif "UPV_RAG_ADMIN_PASSWORD" not in environment and credential.is_file():
        if os.name == "posix" and credential.stat().st_mode & 0o077:
            raise ValueError("Protege runtime/admin-password con chmod 600.")
        environment["UPV_RAG_ADMIN_PASSWORD"] = credential.read_text(encoding="utf-8")
    return environment


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def ollama_json(origin, endpoint, payload=None, *, timeout):
    data = json.dumps(payload).encode() if payload is not None else None
    request = Request(origin + endpoint, data=data, headers={"Content-Type": "application/json"})
    with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=timeout) as response:
        contents = response.read(1024 * 1024 + 1)
    if len(contents) > 1024 * 1024:
        raise ValueError("Ollama excedió el límite de respuesta")
    return json.loads(contents)


def prepare_ollama(config, services):
    origin = loopback_origin(config.ollama_url, "Ollama")
    try:
        tags = ollama_json(origin, "/api/tags", timeout=2)
    except (URLError, TimeoutError):
        if origin != "http://127.0.0.1:11434" or not unused(11434):
            raise ValueError(f"Ollama no responde en {origin}.")
        ollama = shutil.which("ollama")
        if not ollama:
            raise ValueError("Instala Ollama antes de iniciar el kiosco.")
        environment = os.environ | {"OLLAMA_HOST": "127.0.0.1:11434", "OLLAMA_NO_CLOUD": "1"}
        environment.pop("UPV_RAG_ADMIN_PASSWORD", None)
        service = Service("Ollama", [ollama, "serve"], env=environment)
        services.append(service)
        service.start()
        for _ in range(30):
            if service.process.poll() is not None:
                raise ValueError("Ollama terminó durante el arranque.")
            try:
                tags = ollama_json(origin, "/api/tags", timeout=1)
                break
            except (URLError, TimeoutError):
                time.sleep(.5)
        else:
            raise ValueError("Ollama no estuvo disponible después del arranque.")
    else:
        print(f"Ollama: reutilizando el servicio en {origin}", flush=True)

    entries = {entry["name"]: entry for entry in tags.get("models", [])
               if entry.get("name") and not entry.get("remote_model") and not entry.get("remote_host")}
    model = config.ollama_model
    installed = entries.get(model) or entries.get(f"{model}:latest")
    if not installed:
        raise ValueError(f"Falta el modelo de respuesta. Prepara con ollama pull {model}.")
    if config.ollama_digest and installed.get("digest") != config.ollama_digest:
        raise ValueError(f"El digest de {model} no coincide con la configuración del kiosco.")
    if config.pdf_rag_root and MODEL not in entries:
        raise ValueError(f"Falta el modelo de búsqueda. Prepara con ollama pull {MODEL}.")
    print(f"Ollama: cargando {model} en memoria", flush=True)
    try:
        ollama_json(origin, "/api/chat", {"model": model, "messages": [], "stream": False,
                                           "keep_alive": "10m"}, timeout=120)
    except (URLError, TimeoutError) as error:
        raise ValueError(f"No se pudo precargar {model}: {error}") from error


def worker_exists(root):
    lock = ROOT / root / "worker-lock.sqlite"
    if not lock.is_file():
        return False
    try:
        with closing(sqlite3.connect(lock, timeout=0)) as db:
            db.execute("BEGIN EXCLUSIVE")
            db.rollback()
    except sqlite3.OperationalError as error:
        if error.sqlite_errorcode == sqlite3.SQLITE_BUSY:
            return True
        raise
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--start-ollama", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--pdf-worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--without-pdf-worker", action="store_true", help="Inicia el kiosco sin su trabajador")
    parser.add_argument("--set-admin-password", action="store_true", help="Guarda una contraseña local por primera vez")
    args = parser.parse_args()
    services = []
    runtime = ROOT / "runtime"
    try:
        runtime.mkdir(exist_ok=True)
        config = load_config(args.config, runtime)
        if not unused(config.listen_port):
            raise ValueError(f"El puerto del kiosco ya está en uso. Abre http://127.0.0.1:{config.listen_port}/ "
                             "o detén la instancia anterior para aplicar los cambios.")
        environment = admin_environment(runtime, args.set_admin_password)
        prepare_ollama(config, services)
        with TemporaryDirectory(dir=runtime, prefix="kiosk-start-") as directory:
            config_path = Path(directory) / "kiosk.json"
            config_path.write_text(json.dumps(asdict(config)), encoding="utf-8")
            backend = Service("Kiosco", [sys.executable, "-m", "apps.backend.server",
                                         "--config", str(config_path)], env=environment)
            services.append(backend)
            if config.pdf_rag_root and not args.without_pdf_worker:
                python = ROOT / "tools/pdf-ingestion/.venv" / (
                    "Scripts/python.exe" if os.name == "nt" else "bin/python")
                if not python.is_file():
                    raise ValueError("Prepara el trabajador con uv sync --project tools/pdf-ingestion --locked.")
                if worker_exists(config.pdf_rag_root):
                    print("Ingesta PDF: reutilizando el trabajador activo.", flush=True)
                else:
                    worker_env = os.environ.copy()
                    worker_env.pop("UPV_RAG_ADMIN_PASSWORD", None)
                    services.append(Service("Ingesta PDF", [
                        str(python), "-m", "ingestion.pdf_rag_ingest", "--root", config.pdf_rag_root,
                        "worker", "--ollama", config.ollama_url, "--watch",
                    ], env=worker_env))
            for service in services:
                if service.process is None:
                    service.start()
            print(f"Abre http://127.0.0.1:{config.listen_port}/  ·  Ctrl+C para detener", flush=True)
            if not config.piper_model and not config.tts_command:
                print("Voz de salida: prepara Piper o configura eSpeak. Consulta la guía de voz.", flush=True)
            while True:
                time.sleep(2)
                for service in services:
                    service.check()
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError, RuntimeError, TypeError, sqlite3.Error) as exc:
        print(f"Arranque del kiosco: {exc}", file=sys.stderr)
        return 1
    finally:
        for service in reversed(services):
            service.stop()


if __name__ == "__main__":
    raise SystemExit(main())
