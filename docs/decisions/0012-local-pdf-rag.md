# 0012 — Catálogo PDF local e índice híbrido

Se adopta SQLite con FTS5, embeddings Qwen3 locales y originales por hash. Docling conserva páginas y tablas y Tesseract en español recupera texto de páginas que lo necesitan. Cada publicación cambia la generación del catálogo. La consulta comprueba esa generación y la elegibilidad de las citas antes de entregar el resultado. [Arquitectura](../architecture/unified-knowledge-workflow.md)
