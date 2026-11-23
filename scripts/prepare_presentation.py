"""Prepare the optional, versioned LivLiv and Piper assets and configure a local kiosk."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
AVATAR_RELEASE = "https://github.com/livliv-dev/player/releases/download/v0.5.1"
VOICE_REVISION = "e9c8a39444359388adaa94255becb37a5a2b8e51"
VOICE_RELEASE = f"https://huggingface.co/rhasspy/piper-voices/resolve/{VOICE_REVISION}/es"
AVATARS = (
    ("k01", "Sena", "4f8dfedd44f8bdf9d4078daf89cd48f89f1df769a5ce3950cdbfb84fd2852573"),
    ("char07", "Sora", "ffa1573ce2cc6ed24256195af35a658cfe7217e20352c0c873d6e06c260be55e"),
    ("f05", "Tsubaki", "86c5526132423ac3415ab81d992092e3c33c3b4cbb4f55a542e9860a1a02ea4c"),
    ("char06", "Aoi", "ffdbc70d8f2805d58b0682dc5bde5291e0cf8c39adad133d4f506840956b230a"),
    ("d01", "Yui", "eeeb94334949293bfe3acb8d54c9ee78df464a885c1d82bba5fe775f7bcda2f3"),
    ("d02", "Leo", "3ccc519e6f933d531feebd5707070a73f82900a8b408dfb909fc10232cab2729"),
    ("f06", "Neve", "e1e058da0bd59576fd378ceadbc1216c82596aa8116683a7b420feb9427b1382"),
    ("k02", "Elio", "d16a2342fcb5f87963d28cdcd107c06f6c7d579bc25c946023257dbecd229659"),
)
MODELS = (
    ("es_AR/daniela/high", "7ceb1fc0dab349418c5b54a639ae9ee595212d7c9ea422220d8419163d5cc985",
     "aedbf69647e1d754c62ecf8e0366ca5f16af3e768e3c6b5329af6eb6bde3852b"),
    ("es_MX/claude/high", "3ef40a71ea63852cd8ab7e6fa7d2ecdcfa67a0b47c9c48e3f10e02ee02083ea0",
     "1afc81f703c0e4cb3b4d7c0dca096b8b54a98806807f0170cf5eb5557723c12d"),
    ("es_ES/sharvard/medium", "234dc4cf0fdb53ccb76b9b2c4d7ef1330364762674c1b78c1b62d8608c528a54",
     "c3d92a576c2fb5ac5120c9feeb6dd09e6577a564e20c75b91981ee1ceb441a90"),
)


def verified_asset(relative, url, expected):
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        with path.open("rb") as existing:
            actual = hashlib.file_digest(existing, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"{relative}: SHA-256 diferente. Conserva el archivo y revisa su procedencia.")
        return relative

    print(f"Preparando {relative}", flush=True)
    digest = hashlib.sha256()
    size = 0
    with NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False) as output:
        temporary = Path(output.name)
        try:
            with urlopen(url, timeout=45) as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    size += len(chunk)
                    if size > 200 * 1024 * 1024:
                        raise ValueError(f"{relative}: descarga demasiado grande")
                    output.write(chunk)
                    digest.update(chunk)
            output.close()
            if digest.hexdigest() != expected:
                raise ValueError(f"{relative}: SHA-256 diferente")
            temporary.replace(path)
        finally:
            output.close()
            temporary.unlink(missing_ok=True)
    return relative


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="Configuración local existente para actualizar")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    engine = ("tools/neural-voice/.venv/Scripts/python.exe" if os.name == "nt"
              else "tools/neural-voice/.venv/bin/python")
    if not (ROOT / engine).is_file():
        parser.error("Prepara Piper con uv sync --project tools/neural-voice --locked")

    avatars = []
    for asset, name, digest in AVATARS:
        filename = f"{asset}.livliv"
        path = verified_asset(f"runtime/avatars/{filename}", f"{AVATAR_RELEASE}/{filename}", digest)
        avatars.append((name, path))
    models = []
    for source, digest, config_digest in MODELS:
        filename = source.replace("/", "-") + ".onnx"
        url = f"{VOICE_RELEASE}/{source}/{filename}"
        relative = f"runtime/voices/{filename}"
        models.append(verified_asset(relative, url, digest))
        verified_asset(relative + ".json", url + ".json", config_digest)

    config.update(
        avatar_name=avatars[0][0], avatar_file=avatars[0][1],
        avatar_attribution=f"{avatars[0][0]} · LivLiv (livliv.ai)",
        avatar_choices={name.lower(): {"name": name, "file": path, "attribution": f"{name} · LivLiv (livliv.ai)"}
                        for name, path in avatars[1:]},
        piper_python=engine, piper_model=models[0], voice_name="Daniela · Argentina",
        voice_choices={
            "claude": {"name": "Claude · México", "model": models[1]},
            "sharvard-f": {"name": "Sharvard · España (femenina)", "model": models[2], "speaker": 1},
            "sharvard-m": {"name": "Sharvard · España (masculina)", "model": models[2], "speaker": 0},
        },
    )
    with NamedTemporaryFile("w", encoding="utf-8", dir=args.config.parent, delete=False) as handle:
        updated = Path(handle.name)
        json.dump(config, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    updated.replace(args.config)
    print(f"Ocho avatares y cuatro voces configurados en {args.config}")


if __name__ == "__main__":
    main()
