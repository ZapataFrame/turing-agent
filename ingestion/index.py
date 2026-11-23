"""Build and read the local index from approved public documents."""

import argparse
import json
import math
import os
import re
import sys
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from scripts.check_m1_artifacts import (
    PUBLIC, ROOT, check_document_dates, check_source_catalog, errors_for, read_json, validators,
)
from scripts.corpus_review import audit_reviews, document_digest

DEFAULT_INDEX = ROOT / "runtime/index.json"
FORMAT_VERSION = 1
STOPWORDS = frozenset(
    "a al algo ante cada como con cual cuando de del desde donde el ella en entre era es esa ese "
    "esta este fue ha hay la las le les lo los me mi nos o para pero por porque que se si sin sobre "
    "son su sus te tu un una uno y yo".split()
)


def tokens(text):
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return [word for word in re.findall(r"[^\W_]+", plain) if word not in STOPWORDS]


def load_documents(public=PUBLIC, *, require_reviewed=True):
    schema = validators([public / "document.schema.json"])["document.schema.json"]
    documents = {}
    for path in sorted((public / "documents").glob("*.json")):
        try:
            document = read_json(path)
            errors = errors_for(schema, document)
            if errors:
                error = errors[0]
                field = ".".join(map(str, error.absolute_path)) or "<root>"
                raise ValueError(f"{field}: {error.message}")
            key = document["document_id"]
            if key in documents:
                raise ValueError(f"duplicate document ID {key}")
            check_document_dates(document)
            url = urlsplit(document["source_url"])
            if not url.hostname or url.username is not None or url.password is not None:
                raise ValueError("source_url must identify a public host without credentials")
            if len(document["content"].split()) > 150 or not tokens(document["content"]):
                raise ValueError("content must have searchable text and at most 150 words")
            documents[key] = document
        except (OSError, ValueError) as exc:
            raise ValueError(f"{path.name}: {exc}") from exc
    check_source_catalog(documents, root=public.parents[2])
    review = audit_reviews(read_json(public / "reviews.json"), documents.values(),
                           require_reviewed=require_reviewed,
                           schema_path=public.parents[2] / "config/corpus-review.schema.json")
    for key in review["rejected"]:
        del documents[key]
    return documents


class Index:
    def __init__(self, documents):
        if not documents:
            raise ValueError("The index needs at least one document")
        self.documents = documents
        self.fragments = {
            "fragment-" + digest[:32]: document
            for digest, document in ((document_digest(doc), doc) for doc in documents.values())
        }
        if len(self.fragments) != len(documents):
            raise ValueError("Duplicate fragment identifier")
        self.counts = {
            key: Counter(tokens(doc["title"] + " " + doc["content"]))
            for key, doc in self.fragments.items()
        }
        self.lengths = {key: counts.total() for key, counts in self.counts.items()}
        self.average_length = sum(self.lengths.values()) / len(self.lengths)
        self.frequencies = Counter(term for counts in self.counts.values() for term in counts)
        self.snapshot = {
            "format_version": FORMAT_VERSION,
            "tokenizer": "unicode-words-es-1",
            "ranking": {"algorithm": "bm25", "k1": 1.2, "b": 0.75},
            "fragments": [
                {"fragment_id": key, "document_digest": document_digest(doc), "document": doc}
                for key, doc in sorted(self.fragments.items())
            ],
        }

    def search(self, question, limit=5, *, ranking="bm25"):
        if not 1 <= limit <= 8 or ranking not in {"bm25", "overlap"}:
            raise ValueError("Invalid retrieval configuration")
        query = sorted(set(tokens(question)) & self.frequencies.keys())
        scored = []
        for key, counts in self.counts.items():
            matches = [term for term in query if counts[term]]
            if not matches:
                continue
            score = len(matches)
            if ranking == "bm25":
                length_weight = 1.2 * (0.25 + 0.75 * self.lengths[key] / self.average_length)
                score = sum(
                    math.log1p((len(self.fragments) - self.frequencies[term] + 0.5)
                               / (self.frequencies[term] + 0.5))
                    * (counts[term] * 2.2) / (counts[term] + length_weight)
                    for term in matches
                )
            scored.append((score, key))
        ranked = sorted(scored, key=lambda item: (-item[0], item[1]))[:limit]
        return [(key, self.fragments[key]) for _, key in ranked]

    def write(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
        try:
            temporary.write_text(json.dumps(self.snapshot, ensure_ascii=False, sort_keys=True) + "\n",
                                 encoding="utf-8")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    @classmethod
    def open(cls, path, public=PUBLIC):
        expected = cls(load_documents(public))
        if read_json(Path(path)) != expected.snapshot:
            raise ValueError("Index differs from the approved corpus or index format. Rebuild it.")
        return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_INDEX)
    args = parser.parse_args()
    try:
        index = Index(load_documents())
        index.write(args.output)
    except (OSError, ValueError) as exc:
        print(f"Index build failed: {exc}", file=sys.stderr)
        return 1
    print(f"Indexed {len(index.fragments)} approved fragments in {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
