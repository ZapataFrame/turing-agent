"""Resolve dated news requests and reject unrelated document matches."""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .query_context import normalized

try:
    KIOSK_TIMEZONE = ZoneInfo("America/Monterrey")
except ZoneInfoNotFoundError:
    # Windows may lack the IANA database. Campus prototype calendar: UTC-6.
    KIOSK_TIMEZONE = timezone(timedelta(hours=-6), "America/Monterrey")
MONTHS = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre")
RELATIVE_DAY = re.compile(r"\b(?:el\s+)?(?:dia\s+de\s+)?(anteayer|ayer|hoy)\b")
NEWS = re.compile(r"\b(?:noticias?|sucesos?|acontecimientos?|que (?:paso|ocurrio|sucedio))\b")


def local_today():
    return datetime.now(KIOSK_TIMEZONE).date()


@dataclass(frozen=True)
class NewsRequest:
    day: date
    place: str
    query: str

    def supports(self, content):
        text = normalized(content)
        d = self.day
        dates = (rf"\b{d.isoformat()}\b",
                 rf"\b0?{d.day}[/.-]0?{d.month}[/.-]{d.year}\b",
                 rf"\b0?{d.day}\s+de\s+{MONTHS[d.month - 1]}\s+(?:de\s+)?{d.year}\b")
        place = r"\b" + r"\s+".join(map(re.escape, self.place.split())) + r"\b"
        return bool((not self.place or re.search(place, text))
                    and any(re.search(pattern, text) for pattern in dates))


def dated_news_request(question, *, today=None):
    """Only explicit event/news questions receive calendar-day coverage checks."""
    text = normalized(question)
    if not NEWS.search(text):
        return None
    relative = RELATIVE_DAY.search(text)
    explicit = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    if relative:
        day = (today or local_today()) - timedelta(days={"hoy": 0, "ayer": 1, "anteayer": 2}[relative[1]])
        topic = RELATIVE_DAY.sub("", text)
        label = f"{day.day} de {MONTHS[day.month - 1]} de {day.year} ({day.isoformat()})"
        query = RELATIVE_DAY.sub(label, text)
    elif explicit:
        try:
            day = date.fromisoformat(explicit[1])
        except ValueError:
            return None
        topic, query = text.replace(explicit[1], ""), text
    else:
        return None
    location = re.search(r"\ben\s+([^?!.()]+)", topic)
    place = " ".join(location[1].split()) if location else ""
    if place == "ciudad victoria":
        query += " Tamaulipas México"
    return NewsRequest(day, place, query)
