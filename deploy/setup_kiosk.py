"""Prepare local kiosk dependencies; never import a corpus or enable web search."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener, urlopen


REPO_ROOT = Path(__file__).resolve().parents[1]
ROOT = REPO_ROOT
UV_VERSION = "0.13.6"
MODELS = {
    "phi4-mini:latest": "78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753",
    "qwen3-embedding:0.6b-q8_0": "ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d",
}
HUB_ASSETS = (
    ("Qwen/Qwen3-Embedding-0.6B", "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
     "qwen3-embedding-tokenizer", "tokenizer.json"),
    ("docling-project/docling-layout-heron", "8f39ad3c0b4c58e9c2d2c84a38465abf757272d8",
     "docling-models/docling-project--docling-layout-heron", None),
    ("docling-project/docling-models", "fc0f2d45e2218ea24bce5045f58a389aed16dc23",
     "docling-models/docling-project--docling-models", None),
)
DOWNLOADS = (
    ("runtime/voices/kokoro/kokoro-v1.0.onnx",
     "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
     "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
    ("runtime/voices/kokoro/voices-v1.0.bin",
     "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
     "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
    ("runtime/rag-assets/tessdata/spa.traineddata",
     "https://raw.githubusercontent.com/tesseract-ocr/tessdata/4.1.0/spa.traineddata",
     "0b0fcbb4665189e01ab8019e591f014dd7260460de072543edd4b2cb4ede7c96"),
    ("runtime/rag-assets/tessdata/osd.traineddata",
     "https://raw.githubusercontent.com/tesseract-ocr/tessdata/4.1.0/osd.traineddata",
     "e19f2ae860792fdf372cf48d8ce70ae5da3c4052962fe22e9de1f680c374bb0e"),
)


def run(argv, **kwargs):
    print("+ " + " ".join(map(str, argv)), flush=True)
    return subprocess.run(list(map(str, argv)), cwd=ROOT, check=True, **kwargs)


def executable(name):
    return shutil.which(name + ".cmd") or shutil.which(name) if os.name == "nt" else shutil.which(name)


def uv_path():
    local = ROOT / "runtime/bootstrap/uv" / ("uv.exe" if os.name == "nt" else "uv")
    return str(local) if local.is_file() else executable("uv") or "uv"


def digest(path):
    hasher = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def download(path, url, expected):
    """Reuse verified files and replace only after a complete, verified download."""
    if path.is_file() and digest(path) == expected:
        print(f"Verificado: {path.relative_to(ROOT)}", flush=True)
        return
    print(f"Descargando {path.name}…", flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", suffix=".part", delete=False) as out:
            temporary = Path(out.name)
            with urlopen(url, timeout=90) as response:
                total = 0
                while chunk := response.read(1024 * 1024):
                    total += len(chunk)
                    if total > 512 * 1024 * 1024:
                        raise ValueError("Descarga mayor que el límite de 512 MiB")
                    out.write(chunk)
        if digest(temporary) != expected:
            raise ValueError(f"SHA-256 incorrecto: {path.name}; se conserva el archivo anterior")
        temporary.replace(path)
        print(f"Descargado y verificado: {path.name}", flush=True)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def ollama_tags():
    # Never inherit a remote OLLAMA_HOST or a proxy for local inference.
    request = Request("http://127.0.0.1:11434/api/tags")
    with build_opener(ProxyHandler({})).open(request, timeout=3) as response:
        return {model["name"]: model["digest"] for model in json.load(response)["models"]}


@contextmanager
def local_ollama():
    process = None
    try:
        try:
            ollama_tags()
        except (URLError, TimeoutError):
            log = ROOT / "runtime/setup/ollama.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            with log.open("ab") as output:
                process = subprocess.Popen([executable("ollama"), "serve"], cwd=ROOT,
                    stdout=output, stderr=subprocess.STDOUT,
                    env=os.environ | {"OLLAMA_HOST": "127.0.0.1:11434", "OLLAMA_NO_CLOUD": "1"})
            for _ in range(60):
                if process.poll() is not None:
                    raise RuntimeError("Ollama no inició; consulta runtime/setup/ollama.log")
                try:
                    ollama_tags()
                    break
                except (URLError, TimeoutError):
                    time.sleep(1)
            else:
                raise RuntimeError("Ollama no responde en loopback tras 60 intentos")
        yield
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def prerequisites(uv):
    missing = [name for name in ("git", "node", "npm", "ollama", "pdftotext", "pdftoppm", "pdfinfo", "pdffonts", "tesseract", "ffmpeg")
               if not executable(name)]
    if missing:
        raise ValueError("Faltan programas: " + ", ".join(missing) + ". En Linux usa ./setup-kiosk.sh --system; consulta la guía para Windows.")
    version = subprocess.check_output([uv, "--version"], text=True).split()
    if version[:2] != ["uv", UV_VERSION]:
        raise ValueError(f"Se requiere uv {UV_VERSION}; ejecuta el lanzador setup-kiosk.sh o setup-kiosk.ps1")
    if int(subprocess.check_output([executable("node"), "--version"], text=True).strip().lstrip("v").split(".")[0]) < 18:
        raise ValueError("Se requiere Node.js 18 o posterior (22 recomendado)")
    subprocess.run([executable("git"), "lfs", "version"], cwd=ROOT, check=True, capture_output=True)
    filters = subprocess.run([executable("ffmpeg"), "-filters"], text=True, capture_output=True, check=True)
    if "rubberband" not in filters.stdout:
        raise ValueError("FFmpeg debe incluir el filtro rubberband para los perfiles de voz")


def speech_downloads():
    manifest = json.loads((REPO_ROOT / "tools/speech-input/model.json").read_text(encoding="utf-8"))
    for item in manifest["files"]:
        yield (
            f"runtime/voices/whisper-base/{item['name']}",
            f"https://huggingface.co/{manifest['repo']}/resolve/{manifest['revision']}/{item['name']}",
            item["sha256"],
        )


def all_downloads():
    return (*DOWNLOADS, *speech_downloads())


def project_commands(uv):
    return [
        ["git", "lfs", "install", "--local"],
        ["git", "lfs", "pull", "--include=assets/presentation/avatars/**"],
        ["git", "lfs", "fsck"],
        [executable("npm") or "npm", "ci", "--prefix", "assets/avatars", "--ignore-scripts", "--no-audit", "--no-fund"],
        [uv, "sync", "--locked", "--python", "3.14.9"],
        [uv, "sync", "--project", "tools/pdf-ingestion", "--locked", "--python", "3.13"],
        [uv, "sync", "--project", "tools/kokoro-voice", "--locked", "--python", "3.13"],
        [uv, "sync", "--project", "tools/speech-input", "--locked", "--python", "3.13"],
    ]


def hub_commands(uv):
    for repo, revision, folder, filename in HUB_ASSETS:
        yield [uv, "run", "--project", "tools/pdf-ingestion", "--locked", "--no-sync", "hf", "download", repo,
               *([filename] if filename else []), "--revision", revision,
               "--local-dir", str(Path("runtime/rag-assets") / folder)]


def install(uv):
    prerequisites(uv)
    for command in project_commands(uv):
        run(command)
    for relative, url, expected in all_downloads():
        download(ROOT / relative, url, expected)
    for command in hub_commands(uv):
        run(command, env=os.environ | {"HF_HUB_OFFLINE": "0"})
    with local_ollama():
        installed = ollama_tags()
        for name, expected in MODELS.items():
            if name not in installed:
                run([executable("ollama"), "pull", name], env=os.environ | {"OLLAMA_HOST": "127.0.0.1:11434", "OLLAMA_NO_CLOUD": "1"})
            elif installed[name] != expected:
                raise ValueError(f"El modelo {name} tiene otro digest; se conserva y no se sustituye automáticamente")
            if ollama_tags().get(name) != expected:
                raise ValueError(f"El digest descargado de {name} no coincide con el probado; revisa la guía antes de iniciar")
    run([executable("tesseract"), "--tessdata-dir", "runtime/rag-assets/tessdata", "--list-langs"])
    profile = ROOT / "runtime/kiosk.json"
    if not profile.exists():
        with profile.open("x", encoding="utf-8") as target:
            target.write((ROOT / "config/kiosk.example.json").read_text(encoding="utf-8"))
    print("Dependencias preparadas. Se conservan .env, la configuración existente y el catálogo.\n"
          "Ejecuta ./start-kiosk.sh; añade --set-admin-password solo para crear la contraseña por primera vez. Carga PDF desde /admin/.\n"
          "Para compilar el corpus del prototipo, sigue docs/operations/manual-installation.md; esta instalación no activa documentos.")


def check(uv):
    errors = []
    try:
        prerequisites(uv)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        errors.append(str(exc))
    for relative, _, expected in all_downloads():
        path = ROOT / relative
        if not path.is_file() or digest(path) != expected:
            errors.append("Falta o difiere del SHA-256 fijado: " + relative)
    for _, _, folder, filename in HUB_ASSETS:
        path = ROOT / "runtime/rag-assets" / folder
        if not ((path / filename).is_file() if filename else path.is_dir() and any(path.rglob("*.safetensors"))):
            errors.append("Faltan recursos de ingesta: " + str(path.relative_to(ROOT)))
    for folder in (".venv", "tools/pdf-ingestion/.venv", "tools/kokoro-voice/.venv", "tools/speech-input/.venv"):
        if not (ROOT / folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")).is_file():
            errors.append("Falta entorno: " + folder)
    catalog = ROOT / "assets/presentation/avatars/catalog.json"
    if catalog.is_file():
        for entry in json.loads(catalog.read_text(encoding="utf-8")):
            avatar = ROOT / entry["file"]
            if not avatar.is_file() or digest(avatar) != entry["sha256"]:
                errors.append("Falta materializar el personaje o difiere su hash: " + entry["file"])
    else:
        errors.append("Falta el catálogo de personajes")
    if not (ROOT / "assets/avatars/node_modules/@livliv-dev/player/dist").is_dir():
        errors.append("Falta el reproductor LivLiv")
    try:
        installed = ollama_tags()
        for name, expected in MODELS.items():
            if installed.get(name) != expected:
                errors.append("Falta el modelo o difiere su digest: " + name)
    except (OSError, ValueError, KeyError) as exc:
        errors.append("Ollama no responde en 127.0.0.1:11434; inicia ollama serve para comprobar modelos")
    for message in errors:
        print("[PENDIENTE] " + message)
    if not errors:
        print("Archivos, entornos, herramientas y modelos encontrados. La prueba de voz y la revisión del catálogo se hacen al iniciar.")
    return 1 if errors else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Preparar las dependencias locales del kiosco sin activar documentos ni búsqueda web.",
        epilog="Linux: ./setup-kiosk.sh --system prepara también los paquetes nativos (puede solicitar sudo).")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--plan", action="store_true", help="mostrar pasos sin modificar archivos ni descargar")
    group.add_argument("--check", action="store_true", help="comprobar recursos locales sin instalar ni iniciar servicios")
    args = parser.parse_args(argv)
    uv = uv_path()
    if args.plan:
        for command in [*project_commands(uv), *hub_commands(uv)]:
            print(" ".join(map(str, command)))
        for relative, url, expected in all_downloads():
            print(f"Descargar {url} -> {relative} (SHA-256 {expected})")
        for name, expected in MODELS.items():
            print(f"Ollama en loopback: descargar si falta {name}; verificar {expected}")
        print("Conservar .env y runtime/kiosk.json; no compilar, importar ni activar corpus. Paquetes nativos: opción --system del lanzador Linux.")
        return 0
    if args.check:
        return check(uv)
    try:
        install(uv)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print("Instalación detenida: " + str(exc))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
