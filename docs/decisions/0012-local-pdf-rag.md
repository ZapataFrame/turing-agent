# 0012 · Catálogo local de PDF e índice híbrido

**Estado.** Implementado para evaluación local. Adopción operativa pendiente de los criterios del plan y de la revisión humana. [Plan](../architecture/local-pdf-rag-implementation-plan.md)

Se conserva una base SQLite por perfil y cada original se identifica por SHA-256. FTS5 cubre términos exactos y la recuperación vectorial compara embeddings normalizados. Qwen3 Embedding se ejecuta en el Ollama local. El proceso de extracción usa Docling y aplica OCR en español a las páginas sin texto utilizable. La revisión registra la huella de la versión antes de activar su generación. La actualización y retirada pasan por una transacción del catálogo.

SQLite evita desplegar otro servidor para una estación. El recorrido vectorial exacto permite comprobar recuperación antes de introducir un índice aproximado. El coste se medirá con el volumen completo y las consultas del kiosco. PostgreSQL y pgvector pasan a evaluación si se necesita un catálogo compartido. La recuperación y los catálogos se encapsulan en interfaces locales. Una migración deberá comprobar integridad, procedencia y paridad del ranking.

El banco inicial y sus resultados forman parte de la investigación. La disponibilidad de candidatos, la calidad de los pasajes, la respuesta del modelo y la aceptación de fuentes se verifican por separado. Los artefactos del experimento permanecen en su propio perfil. [Operación](../operations/local-pdf-rag.md)
