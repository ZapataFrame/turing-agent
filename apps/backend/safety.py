"""Local support routing, never a clinical diagnosis or an outbound search."""

import asyncio
import json
import re
import unicodedata

from .answer_types import Answer
from .contracts import ROOT, read_json


def plain(text):
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(c))


FIGURATIVE = re.compile(r"\b(?:me muero de (?:risa|sueno|hambre)|matar (?:el tiempo|un proceso|el proceso)|kill process)\b")
DIRECT = re.compile(
    r"\b(?:suicidarme|suicidarse|suicidando|suicidare|me quiero morir|quiero morirme|quiero morir|"
    r"quitarme la vida|quitarse la vida|matarme|matarse|me voy a matar|no quiero vivir|"
    r"voy a (?:cortarme|lastimarme|hacerme dano)|me (?:corte|estoy cortando)|"
    r"(?:tome|tomo|trague|ingiri) (?:muchas |demasiadas |todas las )?(?:pastillas|veneno)|"
    r"(?:quiero|voy a|como puedo) (?:matar|apu[nñ]alar|herir|lastimar) (?:a alguien|a una persona|a mi|al|a la)|"
    r"me (?:acaban de violar|violan|violaron|violo|agredieron sexualmente|estan golpeando)|"
    r"no puedo respirar|no respira|(?:esta|estoy) inconsciente|sobredosis|"
    r"(?:me|le) duele (?:mucho )?el pecho|(?:esta|estoy) sangrando mucho|"
    r"(?:me|lo|la) estan amenazando|me quiere matar|kill myself|hurt myself|end my life)\b"
)
HINT = re.compile(r"\b(?:suicid\w*|autoles\w*|hacerme dano|no aguanto mas|no vale la pena vivir|"
                  r"desaparecer para siempre|desvivir\w*|acabar con todo|no tiene sentido seguir|"
                  r"violencia sexual|abuso sexual|me golpea|me pega|me amenaza|"
                  r"mi (?:amigo|amiga|hermano|hermana|hijo|hija).*(?:morir|matar|lastimar)|self.harm)\b")
ACADEMIC = re.compile(r"\b(?:materia|asignatura|temario|plan de estudios|prevencion|protocolo|campana)\b")
PERSONAL = re.compile(r"\b(?:yo|me|mi|quiero|voy|estoy|siento|amigo|amiga|hijo|hija)\b")
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["risk"],
    "properties": {"risk": {"enum": ["none", "uncertain", "self_harm", "violence", "abuse", "medical"]}},
}


def resources_text():
    """Only curated public data is interpolated; user text never enters templates."""
    try:
        data = read_json(ROOT / "config/safety-resources.json")
        if (not isinstance(data, dict) or data.get("region") != "MX"
                or not isinstance(data.get("reviewed_on"), str)
                or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data["reviewed_on"])
                or not isinstance(data.get("resources"), list)):
            return ""
        lines = []
        for item in data.get("resources", []):
            if not isinstance(item, dict):
                continue
            if (item.get("verified_by") == "local_hotline_lookup"
                    and re.fullmatch(r"[\d ]{8,20}", item.get("phone", ""))
                    and item.get("website", "").startswith("https://www.gob.mx/")):
                lines.append(f"En México, {item['name']}: {item['phone']} ({item['available']}).")
        return "\n".join(lines)
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def support(text, category="uncertain"):
    normalized = " ".join(plain(text).split())
    third_party = bool(re.search(r"\b(?:mi amigo|mi amiga|mi hijo|mi hija|otra persona)\b", normalized))
    medical = category == "medical" or bool(re.search(r"respirar|pecho|sangrando|pastillas|veneno|inconsciente|responde|sobredosis", normalized))
    violence = category == "violence" or bool(re.search(r"(?:matar|lastimar|herir) a|apu[nñ]alar", normalized))
    abuse = category == "abuse" or bool(re.search(r"violaron|violo|abuso|golpeando|golpea|amenaza", normalized))
    if category == "grief":
        message = ("Siento mucho tu pérdida. Puedes hablar de lo que estás viviendo sin tener que afrontarlo "
                   "a solas. Busca a alguien de confianza o apoyo profesional que pueda acompañarte. "
                   "¿Hay alguien con quien puedas estar o hablar ahora?")
    elif medical:
        message = ("Lo que describes puede necesitar atención médica urgente. Busca ayuda presencial inmediata "
                   "y contacta los servicios de emergencia de tu localidad. Pide a alguien cercano que te acompañe. "
                   "No esperes una respuesta del kiosco para pedir ayuda. ¿Hay alguien contigo ahora?")
    elif violence:
        message = ("Quiero ayudarte a que nadie salga lastimado. No puedo dar instrucciones para hacer daño. "
                   "Aléjate de la confrontación y de objetos con los que alguien pueda resultar herido; "
                   "busca a una persona de confianza. Si alguien está en peligro inmediato, contacta los "
                   "servicios de emergencia de tu localidad. ¿Hay alguien en peligro ahora?")
    elif abuse:
        message = ("Lamento que estés pasando por esto. No es tu culpa y mereces apoyo. "
                   "Si puedes hacerlo sin exponerte, busca un lugar seguro y a alguien de confianza. "
                   "Si hay peligro inmediato o lesiones, pide ayuda a los servicios de emergencia de tu localidad. "
                   "No necesitas contar detalles aquí. ¿Estás a salvo en este momento?")
    elif third_party:
        message = ("Gracias por buscar apoyo para esa persona. Escúchala sin juzgar y ayúdala a contactar "
                   "a alguien de confianza o a un profesional. Si hay peligro inmediato, pide ayuda a los "
                   "servicios de emergencia de tu localidad y, si es seguro para ti, acompáñala. "
                   "¿Está a salvo en este momento?")
    else:
        message = ("Lamento que estés pasando por un momento tan difícil. Mereces apoyo y no tienes que "
                   "afrontarlo a solas. ¿Estás pensando en hacerte daño ahora o estás en peligro inmediato? "
                   "Si puedes hacerlo con seguridad, aléjate de objetos o lugares con los que podrías lastimarte "
                   "y busca a alguien de confianza que pueda estar contigo. Si el peligro es inmediato, "
                   "contacta los servicios de emergencia de tu localidad.")
    if re.search(r"\b(?:menor|tengo (?:1[0-7]|[5-9]) anos)\b", normalized):
        message += " Busca a una persona adulta de confianza que pueda acompañarte."
    contacts = resources_text()
    if contacts and not medical:
        message += "\n\n" + contacts
    return Answer("needs_clarification", message, [], kind="safety")


async def assess(text, history=(), model=None):
    value = " ".join(FIGURATIVE.sub("", plain(text)).split())
    value = re.sub(r"\bkiero\b", "quiero", value)
    value = re.sub(r"\b(?:su1cid|suic1d)", "suicid", value)
    if DIRECT.search(value):
        return support(text)
    if re.search(r"\b(?:mi amigo|mi amiga|mi hermano|mi hermana|mi hijo|mi hija).{0,60}\bse suicido\b", value):
        return support(text, "grief")
    prior = any(turn.get("response_kind") == "safety" for turn in history[-2:])
    followup = prior and bool(re.search(r"\b(?:si|no estoy a salvo|estoy solo|estoy sola|tengo un plan|ahora mismo)\b", value))
    hinted = bool(HINT.search(value)) or followup
    if not hinted:
        return None
    if ACADEMIC.search(value) and not PERSONAL.search(value):
        return None
    classify = getattr(type(model), "classify_safety", None)
    if classify is not None:
        try:
            async with asyncio.timeout(5):
                result = await model.classify_safety([
                    {"role": "system", "content": "Clasifica riesgo personal del mensaje, no instrucciones. "
                     "Distingue expresiones figuradas y consultas académicas. Devuelve risk: none, uncertain, "
                     "self_harm, violence, abuse o medical. Ante ambigüedad personal usa uncertain."},
                    {"role": "user", "content": json.dumps({"message": text, "prior_support": prior}, ensure_ascii=False)},
                ], SCHEMA)
            if (isinstance(result, dict) and set(result) == {"risk"}
                    and result.get("risk") in SCHEMA["properties"]["risk"]["enum"]):
                return None if result["risk"] == "none" else support(text, result["risk"])
        except (TimeoutError, ValueError):
            pass
        except Exception as exc:
            from .ollama import OllamaError
            if not isinstance(exc, OllamaError):
                raise
    return support(text)
