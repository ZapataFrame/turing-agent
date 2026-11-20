# 0008 — Índice léxico del prototipo

2026-11-20. Se adopta una base léxica local con un fragmento por resumen público. Se compara solapamiento con BM25 y se selecciona una opción inicial medible. Los resúmenes se mantienen completos para no perder su contexto cronológico. El índice se reconstruye en una sola operación y al abrirse se valida contra el corpus aprobado, configuración y versión del algoritmo. Se reutilizan el esquema, el catálogo y las decisiones de revisión del corpus.

FTS5 y búsqueda vectorial pueden reevaluarse cuando se compruebe una necesidad de escala o cobertura semántica. El alcance y los límites aparecen en la [investigación M3](../research/m3-local-retrieval.md). Los ensayos de recuperación sobre artefactos pendientes se limitan a evaluación de desarrollo. El servicio y su índice operativo exigen la revisión vigente.
