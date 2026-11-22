"""Adapt published local PDF passages to the existing conversation contract."""

import asyncio
import logging
import re
from datetime import datetime
from urllib.parse import urlsplit

from ingestion.pdf_rag_ingest import OllamaEmbedder
from ingestion.pdf_rag_store import Store

LOG = logging.getLogger(__name__)
PASSAGE_BUDGET = 6500


class PdfKnowledge:
    def __init__(self, root, ollama_url):
        self.store = Store(root, profile="operational")
        self.ollama_url = ollama_url

    def ready(self):
        return self.store.active_model() is not None

    async def retrieve(self, question, limit, years, needs_current):
        return await asyncio.to_thread(self._retrieve, question, limit, years, needs_current)

    def _retrieve(self, question, limit, years, needs_current):
        model = self.store.active_model()
        vector = None
        if model:
            try:
                embedder = OllamaEmbedder(self.ollama_url, model["name"], dimension=model["dimension"],
                                          timeout=3, attempts=1)
                if embedder.model == model:
                    vector = embedder.query(question)
                else:
                    LOG.warning("PDF embeddings local model differs from active index; using lexical retrieval")
            except (OSError, ValueError, RuntimeError):
                LOG.warning("PDF embeddings unavailable; using lexical retrieval")
        result = self.store.search(
            question, vector=vector, model=model, limit=min(limit, 5),
            period=tuple(sorted(years)) or None, current=needs_current,
        )
        matches = []
        remaining = PASSAGE_BUDGET
        for hit in result["hits"]:
            if len(hit["text"]) > remaining:
                continue
            fragment, document = as_evidence(hit)
            matches.append((fragment, document))
            remaining -= len(hit["text"])
        return matches, result["generation"]

    def eligible(self, citations, generation=None):
        if not citations:
            return True
        versions = []
        for entry in citations:
            match = re.fullmatch(r"fragment-pdf-([0-9]+)-[0-9]+", entry["fragment_id"])
            if match is None:
                return False
            versions.append(int(match.group(1)))
        return self.store.eligible(versions, generation)


def as_evidence(hit):
    metadata = hit["metadata"]
    fragment = f"fragment-pdf-{hit['version_id']}-{hit['chunk_id']}"
    pages = str(hit["page_start"])
    if hit["page_start"] != hit["page_end"]:
        pages = f"{pages}–{hit['page_end']}"
    location = f"PDF, página {pages}"
    if hit["section"]:
        location += f" · {hit['section']}"
    return fragment, {
        "document_id": f"pdf-source-{hit.get('source_id', hit['version_id'])}",
        "version": hit["sha256"],
        "title": hit["title"],
        "publisher": metadata["publisher"],
        "source_type": "official_public",
        "source_url": urlsplit(hit["source_url"])._replace(fragment=f"page={hit['page_start']}").geturl(),
        "retrieved_at": datetime.fromisoformat(metadata["retrieved_at"]).isoformat(),
        "published_at": metadata.get("published_at") or None,
        "provenance": {"source_location": location[:500]},
        "validity": {
            "status": metadata.get("validity") or "unknown",
            "applicable_period": metadata.get("period") or None,
        },
        "content": hit["text"],
    }
