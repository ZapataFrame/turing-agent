# M3 — Recuperación local reproducible

La implementación del corpus JSON de M1 conserva un fragmento por documento. Los resúmenes tienen hasta 150 palabras y conservan sus matices de fecha e incertidumbre. La normalización para búsqueda quita diacríticos, usa minúsculas y elimina palabras funcionales frecuentes. El texto original se conserva para cita. Por ejemplo, «admisión 2025» busca tokens de tema y año y recupera un fragmento con su versión y ubicación en el original. La recuperación del catálogo PDF se describe en la [decisión 0012](../decisions/0012-local-pdf-rag.md).

| Alternativa | Mantenimiento y recursos | Español y operación |
| --- | --- | --- |
| Léxico en memoria con solapamiento o BM25 | Índice JSON pequeño, reconstrucción completa y cálculo en CPU con dependencias de biblioteca estándar. Sin embeddings. | Tolera tilde ausente. Sin sinónimos ni interpretación semántica. Windows posible, pendiente de ensayo. |
| SQLite FTS5 | Índice invertido persistente y BM25. Disponibilidad de la extensión depende de la distribución de Python. SQLite es dominio público. | Léxico local con configuración de tokenizador. |
| Qdrant + embeddings multilingües (por ejemplo BGE-M3) | Servicio, pesos y cómputo adicionales. Permite búsqueda vectorial e híbrida, combinación de ranking léxico y semántico. | La similitud vectorial puede recuperar paráfrasis. Windows, VRAM y calidad deben medirse con el modelo exacto. Qdrant y BGE-M3 tienen licencias propias. |

Se compararon solapamiento y BM25 con el mismo corpus de desarrollo. Top-k es el número máximo de fragmentos candidatos al modelo. La [evaluación híbrida posterior](../../evaluation/reports/local-pdf-rag-execution.md) se realizó sobre el catálogo PDF.

Fuentes consultadas el 2026-11-20. [SQLite FTS5](https://sqlite.org/fts5.html), [Qdrant híbrido](https://qdrant.tech/documentation/search-tuning/hybrid-search/), [BGE-M3](https://huggingface.co/BAAI/bge-m3).

## Ensayo ejecutado

En el ensayo del 20 de noviembre, ambos algoritmos recuperaron los 13 documentos etiquetados de los 12 casos respondibles, con 11 candidatos adicionales por variante. Medianas de 0.025 ms para solapamiento y 0.034 ms para BM25 en una pasada de 16 casos de desarrollo, con tiempo exclusivo de búsqueda. Con top-1, BM25 recuperó 12 de 13 referencias con cero candidatos adicionales. El modo JSON utiliza BM25 con top-2 inicial para preguntas con dos fuentes.
