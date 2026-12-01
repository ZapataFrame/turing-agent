"""Normalize Spanish terms for PDF retrieval and query matching."""

import re
import unicodedata

STOPWORDS = frozenset(
    "a al algo ante cada como con cual cuando de del desde donde el ella en entre era es esa ese "
    "esta este fue ha hay la las le les lo los me mi nos o para pero por porque que se si sin sobre "
    "son su sus te tu un una uno y yo".split()
)


def tokens(text):
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return [word for word in re.findall(r"[^\W_]+", plain) if word not in STOPWORDS]
