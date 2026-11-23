# Ejecución del RAG local de PDF

**21 de noviembre de 2026 · Linux de desarrollo · Validación en curso.**

Se implementaron la ingesta, el catálogo, el portal y la conexión al kiosco. Los 191 PDF y sus 217 registros de procedencia se verificaron contra el manifiesto y se registraron sin rechazos de importación. Este informe registra las mediciones iniciales y el cierre del lote experimental. La evaluación de contenido y la aceptación en el equipo objetivo siguen pendientes. [Decisión y criterios](../../docs/decisions/0012-local-pdf-rag.md)

| Tarea | Resultado observado |
|---|---|
| R01 · Preparación | Descargado `qwen3-embedding:0.6b-q8_0` (639 150 858 bytes). Ollama 0.34.4 devolvió embeddings de 1 024 dimensiones. Phi-4 Mini ya estaba en el equipo. Docling 2.139.0 y los recursos de OCR se prepararon en el trabajador separado. |
| R02 · Catálogo | SQLite conserva versiones, procedencia, lotes, trabajos, checkpoints, decisiones y generaciones. Pruebas unitarias verificaron deduplicación, recuperación y respaldo. |
| R03 · Extracción | Se ejecutaron PDF de texto, tablas y un escaneo. El calendario escaneado `41f2a91325e20cc0…` obtuvo OCR en página 1. En tablas se conserva página y estructura detectada. Docling informó pérdida de celdas en una cuadrícula durante la ingesta masiva. Ese aviso y las páginas de OCR requieren cotejo antes de publicar. Se incorporó el recurso de orientación de Tesseract y se reencolaron los errores del primer arranque. |
| R04 · Recuperación | Se ejecutó FTS5 más recuperación vectorial exacta. Se comprobó el coste en la primera muestra. La migración coordinada a otro modelo y el rendimiento con toda la colección requieren una prueba adicional. |
| R05 · Portal | Brave pasó el inicio de sesión, carga múltiple, duplicado, archivo inválido y persistencia del lote al recargar. El navegador también mostró la página 6 de una convocatoria UPV junto con sus fragmentos reales. Se implementaron vistas de metadatos, original, contenido, fragmentos y versiones. |
| R06 · Kiosco | Pruebas con catálogo sintético verificaron borrador, publicación, cita de página, filtro temporal, retirada y retirada durante una generación. En una prueba con Phi-4 Mini y documentos experimentales, la consulta positiva agotó el plazo mientras continuaba la ingesta. |
| R07 · Colección | Los 191 archivos tienen trabajo registrado en `runtime/rag-experiment/`. El banco completo de recuperación queda esperando que la cola alcance un estado terminal. |
| R08 · Aceptación | La decisión de revisión, publicación y validación en el equipo objetivo queda a cargo del responsable. El lote experimental continúa separado del kiosco. |

Digests comprobados en Ollama:

- Qwen3 Embedding: `ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d`.
- Phi-4 Mini: `78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753`.

Último corte local (20:46 CST). **12 PDF procesados**, **143 fragmentos vectorizados**, 178 en cola y 0 errores terminales en ese corte.

## Primera medición con datos reales

Se ejecutaron 16 preguntas para las que sus PDF ya estaban procesados. Ambas búsquedas devolvieron el PDF y página esperados en 10/10 de desarrollo y 6/6 de la porción de reserva disponible. **La métrica cuenta candidatos por ubicación**, con independencia de si el texto contiene el dato. En D01 apareció la página de la solicitud sin el importe y en D04 apareció una nota de vigencia sin la duración. Esos dos resultados híbridos muestran que la coincidencia de página sobreestima la evidencia completa.

El p95 de recuperación híbrida mientras transcurría la ingesta fue de **1 533 ms** en las diez preguntas de desarrollo y **1 647 ms** en las seis de reserva. La meta propuesta era 500 ms en caliente. Esta corrida incluye la llamada a embeddings y se realizó durante el procesamiento de documentos. Repetir sin el trabajador y en el equipo objetivo para medir el coste estable.

El banco de 35 preguntas también se ejecutó antes de terminar el lote. Ambas variantes encontraron documento y página en 15/15 de desarrollo y 15/15 de reserva. La generación experimental pasó de 10 a 13 durante esa medición. El p95 fue de 29 817 ms en desarrollo y 7 640 ms en reserva. Tres de los cinco controles devolvieron candidatos híbridos. Son resultados durante la ingesta, con catálogo cambiante. La corrida programada al cierre del lote servirá para obtener candidatos sobre una generación estable, que después requieren calificación de contenido.

En la prueba de conversación, los cinco controles devolvieron `no_evidence` y D05 devolvió `OllamaTimeout` tras unos 63 segundos. Se observó degradación a búsqueda léxica bajo contención. El ensayo acredita el comportamiento de esos controles bajo esa configuración, con el caso positivo pendiente de validación en condiciones estables.

## Verificación y seguimiento

- Suite unitaria con 59 casos. Pasaron 58 y uno quedó omitido. También pasaron dos pruebas focalizadas de fragmentación e importación añadidas durante el cierre.
- Integración HTTP con 18 casos aprobados.
- Verificación de contratos y corpus existentes aprobada, con sus diez decisiones humanas pendientes.
- La regresión de navegador del kiosco tuvo un fallo de temporización al accionar «Detener» con la ingesta en paralelo. Tras mover la captura fuera de ese tramo, la regresión pasó a 1920 × 1080 y 390 × 844.
- Prueba de navegador del portal aprobada en Brave. Las aprobaciones y retiradas verificadas por integración usaron datos sintéticos.
- El banco experimental tiene 15 casos de desarrollo, 15 de reserva y cinco controles. El reporte de candidatos debe cotejarse con los originales para medir evidencia completa y decidir la adopción.

Los resultados de esta ejecución están en `runtime/rag-experiment/`. `import-report.json` identifica cada archivo, `worker-resumed.log` muestra avance, `retrieval-smoke.json` contiene la medición inicial y `answer-smoke.json` contiene la prueba conversacional. `retrieval-priority.json` conserva el banco de 35 preguntas ejecutado con los PDF prioritarios. `retrieval-evaluation.json` se genera al terminar el lote y correr el banco completo. [Preparación y comandos](../../docs/operations/local-pdf-rag.md)

## Cierre del lote experimental · 22 de noviembre de 2026

El catálogo terminó con 188 PDF listos para revisión y tres errores, sin trabajos pendientes. Contiene 4 201 fragmentos y 4 201 embeddings. Una extracción quedó marcada como parcial y otras tres tienen páginas sin texto recuperado. SQLite devolvió `ok` en `PRAGMA quick_check`.

Dos trabajos fallaron al comunicarse con Ollama, el Código de Conducta y una convocatoria AP 2025. El tercero, de becas de Suiza 2018–2019, requiere inspección del original porque el extractor no obtuvo texto.

Se ejecutaron las 35 preguntas sobre la generación estable 189. Ambos métodos encontraron el PDF y la página esperados entre sus cinco resultados en 15/15 casos de desarrollo y 14/15 de reserva. En R05 el pasaje de horarios existe en las páginas 4 y 5 del PDF esperado, pero los primeros resultados híbridos priorizaron otra edición de la convocatoria. El p95 híbrido incluyó la llamada a Ollama y fue 2 051 ms en desarrollo y 504 ms en reserva. Tres de cinco controles recuperaron candidatos. Este ensayo mide recuperación y latencia, con fidelidad del pasaje y abstención del modelo pendientes de evaluación sobre este índice. Los resultados completos están en `runtime/rag-experiment/retrieval-evaluation.json`.
