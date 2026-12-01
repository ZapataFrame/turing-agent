"""Synthetic PDFs and a deterministic embedding adapter for HTTP/browser tests."""

from unittest.mock import Mock, patch

from ingestion.pdf_rag_store import Store

CATALOGUE_TEXT = "El catálogo técnico contiene una ficha de prueba."
EMBEDDING = {"name": "test-embedding", "digest": "1" * 64, "dimension": 2}


def mock_embeddings(store):
    def create(*_args, **_kwargs):
        embedder = Mock(model=store.active_model())
        embedder.query.return_value = [1, 0]
        return embedder

    return patch("apps.backend.pdf_knowledge.OllamaEmbedder", side_effect=create)


def catalogue(root):
    store = Store(root / "catalog")
    publish_passage(store, "fixture", CATALOGUE_TEXT)
    return store


def publish_passage(store, name, text):
    original = store.root.parent / f"{name}.pdf"
    original.write_bytes(f"%PDF-1.7\nSynthetic document {name}".encode())
    item = store.add_pdf(store.create_batch(), original, {
        "title": "Catálogo técnico", "publisher": "Fixture aislada",
        "source_type": "official_public", "source_url": f"https://example.invalid/{name}.pdf",
        "retrieved_at": "2026-11-20T12:00:00Z",
    })
    job = store.claim()
    store.finish(job["id"], [{
        "page_start": 1, "page_end": 1, "section": "Pruebas",
        "text": text, "search_text": text, "vector": [1, 0],
    }], EMBEDDING, page_count=1, extraction={"status": "success"}, auto_publish=True)
    return item["version_id"]
