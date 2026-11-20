# M3 — Recuperación local reproducible

El lector conserva el resumen seleccionado como un fragmento por documento: los textos actuales tienen hasta 150 palabras y los matices de fecha e incertidumbre deben viajar con el contenido. La normalización para búsqueda quita diacríticos, usa minúsculas y elimina palabras funcionales frecuentes. El texto original se conserva para cita. Por ejemplo, «admisión 2025» busca tokens de tema y año, recupera un fragmento y conserva su versión y ubicación en el original para que la respuesta pueda citarlo.

| Alternativa | Mantenimiento y recursos | Español y operación |
| --- | --- | --- |
| Léxico en memoria con solapamiento o BM25 | Índice JSON pequeño, reconstrucción completa y cálculo en CPU con dependencias de biblioteca estándar. Sin embeddings. | Tolera tilde ausente. Sin sinónimos ni interpretación semántica. Windows posible, pendiente de ensayo. |
| SQLite FTS5 | Índice invertido persistente y BM25. Disponibilidad de la extensión depende de la distribución de Python. SQLite es dominio público. | Léxico local con configuración de tokenizador. |
| Qdrant + embeddings multilingües (por ejemplo BGE-M3) | Servicio, pesos y cómputo adicionales. Permite búsqueda vectorial e híbrida, combinación de ranking léxico y semántico. | La similitud vectorial puede recuperar paráfrasis. Windows, VRAM y calidad deben medirse con el modelo exacto. Qdrant y BGE-M3 tienen licencias propias. |

Se comparan solapamiento y BM25 con el mismo corpus de desarrollo; top-k es el número máximo de fragmentos candidatos al modelo y no es decisión de responder. La comparación vectorial e híbrida sigue pendiente. Para elegir embeddings se necesitaría medir recuperación, falsos positivos, latencia, RAM y VRAM, manteniendo congelada la reserva y variando un factor cada vez.

Fuentes consultadas el 2026-11-20. [SQLite FTS5](https://sqlite.org/fts5.html), [Qdrant híbrido](https://qdrant.tech/documentation/search-tuning/hybrid-search/), [BGE-M3](https://huggingface.co/BAAI/bge-m3).

## Ensayo ejecutado

`python -m evaluation.compare_retrieval --top-k 2` sobre desarrollo. Ambos algoritmos recuperaron los 13 documentos etiquetados de los 12 casos respondibles, con 11 candidatos adicionales en cada variante. Medianas de 0.025 ms para solapamiento y 0.034 ms para BM25 en una pasada de 16 casos, sólo búsqueda. Con top-1, BM25 recuperó 12 de 13 referencias con cero candidatos adicionales. Se usa BM25 con top-2 inicial para dar espacio a preguntas con dos fuentes. Estas cifras no miden precisión de la respuesta, memoria total, voz ni GPU y no acreditan reserva.
