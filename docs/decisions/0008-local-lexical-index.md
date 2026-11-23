# 0008 — Índice léxico del prototipo

2026-11-20. Se adopta una base léxica local con un fragmento por resumen público. Se compara solapamiento con BM25 y se selecciona una opción inicial medible. Los resúmenes se mantienen completos para no perder su contexto cronológico. El índice se reconstruye en una sola operación y al abrirse se valida contra el corpus aprobado, configuración y versión del algoritmo. Se reutilizan el esquema, el catálogo y las decisiones de revisión del corpus.

Esta decisión aplica al índice de resúmenes JSON. Su carga ordinaria exige revisión vigente y su modo de demostración permite ensayar las fuentes pendientes. El catálogo PDF de atención incorpora FTS5 y búsqueda vectorial según su propia decisión. [Investigación M3](../research/m3-local-retrieval.md) · [Decisión PDF](0012-local-pdf-rag.md)
