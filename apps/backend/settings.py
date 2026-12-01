"""Load kiosk configuration and local credentials at the process entry points."""

import os
import re
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values

from scripts.check_m1_artifacts import read_json


@dataclass(frozen=True)
class Config:
    kiosk_id: str = "upv-kiosk-local"
    listen_port: int = 8765
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "phi4-mini:latest"
    ollama_digest: str | None = "78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753"
    idle_timeout_seconds: int = 300
    request_timeout_seconds: int = 0
    top_k: int = 2
    pdf_rag_root: str | None = None
    web_search_enabled: bool = False
    stt_url: str | None = None
    tts_command: str | None = None
    tts_voice: str = "es-419"
    piper_python: str | None = None
    piper_model: str | None = None
    kokoro_python: str | None = None
    kokoro_model: str | None = None
    kokoro_voices: str | None = None
    kokoro_voice: str | dict[str, float] | None = None
    kokoro_speed: float = 1.0
    kokoro_lang: str = "es-419"
    kokoro_pitch: float | None = None
    voice_name: str = "Voz principal"
    voice_choices: dict | None = None
    avatar_file: str | None = None
    avatar_name: str = "Personaje principal"
    avatar_choices: dict | None = None
    avatar_attribution: str = "Personaje: LivLiv (livliv.ai)"
    avatar_voices: dict | None = None
    featured_avatar_ids: list[str] | None = None
    avatar_personalities: dict | None = None

    def __post_init__(self):
        from .voice import validate_kokoro_factor, validate_kokoro_voice

        if type(self.web_search_enabled) is not bool:
            raise ValueError("web_search_enabled must be a boolean")
        if not isinstance(self.kiosk_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", self.kiosk_id):
            raise ValueError("Invalid kiosk_id")
        if self.avatar_file is not None:
            self.validate_avatar(self.avatar_name, self.avatar_file, self.avatar_attribution)
        if self.avatar_choices is not None:
            if not isinstance(self.avatar_choices, dict) or len(self.avatar_choices) > 24:
                raise ValueError("avatar_choices must be a catalog of at most 24 packages")
            for key, item in self.avatar_choices.items():
                if not isinstance(key, str) or key in {"default", "imported"} or not re.fullmatch(r"[a-z0-9-]{1,32}", key):
                    raise ValueError("Invalid avatar choice ID")
                if not isinstance(item, dict) or item.keys() != {"name", "file", "attribution"}:
                    raise ValueError("Each avatar choice needs name, file and attribution")
                self.validate_avatar(item["name"], item["file"], item["attribution"])
        if not isinstance(self.voice_name, str) or not self.voice_name.strip():
            raise ValueError("voice_name must be a display name")
        kokoro_fields = (self.kokoro_python, self.kokoro_model, self.kokoro_voices, self.kokoro_voice)
        has_kokoro = any(value is not None for value in kokoro_fields)
        if has_kokoro:
            if not all(value is not None for value in kokoro_fields):
                raise ValueError("kokoro_python, kokoro_model, kokoro_voices and kokoro_voice must be configured together")
            if not isinstance(self.kokoro_model, str) or Path(self.kokoro_model).suffix.lower() != ".onnx":
                raise ValueError("kokoro_model must point to a local .onnx file")
            if not isinstance(self.kokoro_voices, str) or Path(self.kokoro_voices).suffix.lower() != ".bin":
                raise ValueError("kokoro_voices must point to a local .bin file")
            validate_kokoro_voice(self.kokoro_voice)
        validate_kokoro_factor("kokoro_speed", self.kokoro_speed)
        if not isinstance(self.kokoro_lang, str) or not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})?", self.kokoro_lang):
            raise ValueError("kokoro_lang must be a valid BCP-47 language tag")
        if self.kokoro_pitch is not None:
            validate_kokoro_factor("kokoro_pitch", self.kokoro_pitch)
        if self.voice_choices is not None:
            if not isinstance(self.voice_choices, dict) or len(self.voice_choices) > 32:
                raise ValueError("voice_choices must be a catalog of at most 32 entries")
            has_piper = bool(self.piper_python and self.piper_model)
            if self.voice_choices and not (has_piper or has_kokoro):
                raise ValueError("voice_choices requires a primary Piper or Kokoro voice")
            for key, item in self.voice_choices.items():
                if not isinstance(key, str) or key == "default" or not re.fullmatch(r"[a-z0-9-]{1,32}", key):
                    raise ValueError("Invalid voice choice ID")
                if not isinstance(item, dict):
                    raise ValueError("Each voice choice needs a name and model")
                if item.get("engine") == "kokoro":
                    if not has_kokoro:
                        raise ValueError("Kokoro voice choices require a primary Kokoro configuration")
                    if not {"name", "engine", "voice"} <= item.keys() <= {"name", "engine", "voice", "speed", "lang", "pitch"}:
                        raise ValueError("Each Kokoro voice choice needs name, engine and voice")
                    if not isinstance(item["name"], str) or not item["name"].strip():
                        raise ValueError("Each voice choice needs a display name")
                    validate_kokoro_voice(item["voice"])
                    if "speed" in item and item["speed"] is not None:
                        validate_kokoro_factor("speed", item["speed"])
                    if "lang" in item and (not isinstance(item["lang"], str) or not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})?", item["lang"])):
                        raise ValueError("Each Kokoro voice choice lang must be a valid BCP-47 language tag")
                    if "pitch" in item and item["pitch"] is not None:
                        validate_kokoro_factor("pitch", item["pitch"])
                else:
                    if not self.piper_python:
                        raise ValueError("Piper voice choices require piper_python")
                    if not {"name", "model"} <= item.keys() <= {"name", "model", "speaker"}:
                        raise ValueError("Each voice choice needs a name and model")
                    if not isinstance(item["name"], str) or not item["name"].strip():
                        raise ValueError("Each voice choice needs a display name")
        avatars = set(self.avatar_choices or {})
        if self.avatar_file:
            avatars.add("default")
        if self.featured_avatar_ids is not None:
            featured = self.featured_avatar_ids
            if (not isinstance(featured, list) or not featured
                    or any(not isinstance(value, str) or value not in avatars for value in featured)
                    or len(featured) != len(set(featured))):
                raise ValueError("featured_avatar_ids must list unique configured avatars")
        if self.avatar_voices is not None:
            if not isinstance(self.avatar_voices, dict):
                raise ValueError("avatar_voices must map avatar IDs to voice IDs")
            voices = {"default"} | set(self.voice_choices or {})
            for avatar_id, voice_id in self.avatar_voices.items():
                if avatar_id not in avatars or not isinstance(voice_id, str) or voice_id not in voices:
                    raise ValueError("avatar_voices must reference configured avatars and voices")
        if self.avatar_personalities is not None:
            from .personalities import PERSONALITIES

            avatars = set(self.avatar_choices or {}) | ({"default"} if self.avatar_file else set())
            if not isinstance(self.avatar_personalities, dict) or any(
                key not in avatars or not isinstance(value, str) or value not in PERSONALITIES
                for key, value in self.avatar_personalities.items()
            ):
                raise ValueError("avatar_personalities must reference configured avatars and known profiles")
        ranges = {
            "listen_port": (1, 65535), "idle_timeout_seconds": (15, 3600),
            "request_timeout_seconds": (0, 180), "top_k": (1, 8),
        }
        for key, limits in ranges.items():
            value = getattr(self, key)
            if type(value) is not int or not limits[0] <= value <= limits[1]:
                raise ValueError(f"Invalid {key}; use an integer in {limits}")

    @staticmethod
    def validate_avatar(name, file, attribution):
        if not isinstance(file, str) or Path(file).suffix.lower() != ".livliv":
            raise ValueError("Each avatar needs a local .livliv package")
        if not all(isinstance(value, str) and 0 < len(value.strip()) <= 200 for value in (name, attribution)):
            raise ValueError("Each avatar needs a display name and attribution")


ADMIN_PASSWORD = "UPV_RAG_ADMIN_PASSWORD"
TAVILY_API_KEY = "TAVILY_API_KEY"


def boolean_value(value):
    if value.casefold() in {"true", "1", "yes", "on"}:
        return True
    if value.casefold() in {"false", "0", "no", "off"}:
        return False
    raise ValueError("Expected true or false")


ENV_FIELDS = {
    "UPV_WEB_SEARCH_ENABLED": ("web_search_enabled", boolean_value),
    "UPV_KIOSK_ID": ("kiosk_id", str),
    "UPV_KIOSK_PORT": ("listen_port", int),
    "UPV_KIOSK_IDLE_TIMEOUT_SECONDS": ("idle_timeout_seconds", int),
    "UPV_KIOSK_REQUEST_TIMEOUT_SECONDS": ("request_timeout_seconds", int),
    "UPV_PDF_RAG_ROOT": ("pdf_rag_root", str),
    "UPV_RAG_TOP_K": ("top_k", int),
    "UPV_OLLAMA_URL": ("ollama_url", str),
    "UPV_OLLAMA_MODEL": ("ollama_model", str),
    "UPV_OLLAMA_DIGEST": ("ollama_digest", str),
    "UPV_STT_URL": ("stt_url", str),
    "UPV_TTS_COMMAND": ("tts_command", str),
    "UPV_TTS_VOICE": ("tts_voice", str),
    "UPV_PIPER_PYTHON": ("piper_python", str),
    "UPV_PIPER_MODEL": ("piper_model", str),
    "UPV_KOKORO_PYTHON": ("kokoro_python", str),
    "UPV_KOKORO_MODEL": ("kokoro_model", str),
    "UPV_KOKORO_VOICES": ("kokoro_voices", str),
    "UPV_KOKORO_VOICE": ("kokoro_voice", str),
    "UPV_VOICE_NAME": ("voice_name", str),
    "UPV_AVATAR_FILE": ("avatar_file", str),
    "UPV_AVATAR_NAME": ("avatar_name", str),
    "UPV_AVATAR_ATTRIBUTION": ("avatar_attribution", str),
}
PRESENTATION = (
    "stt_url", "tts_command", "tts_voice", "piper_python", "piper_model",
    "kokoro_python", "kokoro_model", "kokoro_voices", "kokoro_voice", "kokoro_speed", "kokoro_lang", "kokoro_pitch",
    "voice_name", "voice_choices", "avatar_file", "avatar_name", "avatar_choices", "avatar_attribution", "avatar_voices",
    "featured_avatar_ids", "avatar_personalities",
)


def kiosk_environment(path: Path):
    """Read only supported values, keeping the project file out of os.environ."""
    values = dotenv_values(path, encoding="utf-8-sig", interpolate=False)
    return {name: os.environ.get(name, values.get(name)) for name in (*ENV_FIELDS, ADMIN_PASSWORD, TAVILY_API_KEY)}


def load_config(explicit: Path | None, runtime: Path, environment, *, preview=False):
    if explicit is not None:
        return Config(**read_json(explicit.resolve()))

    saved = runtime / "kiosk.json"
    if saved.is_file() and not preview:
        values = read_json(saved)
    else:
        presentation = runtime / "kiosk-preview.json"
        saved_presentation = read_json(presentation) if presentation.is_file() else {}
        values = {key: saved_presentation[key] for key in PRESENTATION if key in saved_presentation}
        if not preview:
            values.update(pdf_rag_root="runtime/rag-operational", top_k=5)

    for name, (field, convert) in ENV_FIELDS.items():
        value = environment.get(name)
        if value in (None, "") or (preview and field == "pdf_rag_root"):
            continue
        try:
            values[field] = convert(value)
        except ValueError as exc:
            if convert is boolean_value:
                raise ValueError(f"{name} debe ser true o false.") from exc
            raise ValueError(f"{name} debe ser un número entero.") from exc
    return Config(**values)


def admin_password(runtime: Path, environment):
    password = environment.get(ADMIN_PASSWORD)
    credential = runtime / "admin-password"
    if not password and credential.is_file():
        if os.name == "posix" and credential.stat().st_mode & 0o077:
            raise ValueError("Protege runtime/admin-password con chmod 600.")
        password = credential.read_text(encoding="utf-8")
    if password and not 12 <= len(password) <= 1024:
        raise ValueError(f"{ADMIN_PASSWORD} debe tener entre 12 y 1024 caracteres.")
    return password or None
