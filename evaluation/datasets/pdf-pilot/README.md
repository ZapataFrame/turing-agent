# Piloto de selección de PDFs

Preparado el 2026-11-23 como incremento de M1-05/M1-07 antes de comparar embeddings en M3-R2/M3-06. Conjunto experimental local, sin aprobación humana, activación operativa ni descarga de modelos. Los estados de selección no modifican `reviews.json` ni la base del kiosco.

## Selección y cobertura

Se consultaron 64 páginas públicas del inventario WordPress: 6,331 registros e IDs distintos. El filtro existente marca 219 candidatos; otros 14 coinciden con indicadores de registros personales y 6,098 no se priorizan. No se leyeron esos miles de PDFs y una falta de coincidencia no demuestra inutilidad. La cola de metadatos está en `runtime/pdf-selection/metadata-review.jsonl`.

Se descargaron ocho candidatos. Cuatro forman el banco inicial, tres quedan pendientes y el horario descartado se retiró del disco junto con su texto y miniatura. No se incorporó contenido personal del horario al dataset versionado.

| ID WordPress | Documento | Decisión y motivo |
| --- | --- | --- |
| 45347 | Convocatoria septiembre-diciembre 2026 | `pilot`: texto y listas. Histórico; no acredita próxima admisión. |
| 42883 | Convocatoria septiembre-diciembre 2025 | `pilot`: requisitos, importes y contraste temporal con 2026. Edición con cierre el 2 de mayo. |
| 40798 | Mapa de Mecatrónica, desde septiembre de 2024 | `pilot`: tabla con texto. Solo preguntas de encabezado; relaciones entre asignaturas y cuatrimestres pendientes de extracción estructural cotejada. |
| 39771 | Reglamento de Alumnos, reformas de 2015 | `pilot`: derechos y obligaciones documentados. Vigencia actual sin ratificar; lectura documental de esta versión. |
| 45833 | Calendario 2026-2027 | `needs_layout`: el texto pierde las relaciones entre fechas, colores y flechas. |
| 45434 | Calendario 2025-2026 | `needs_layout`: mismo límite y periodo histórico. |
| 44118 | Calendario escaneado 2025-2026 | `needs_ocr`: Poppler devuelve una página sin texto. Falta OCR y lectura de marcas visuales. |
| 45494 | IM ESTANCIAS | `excluded`: era un horario de carga académica, no una descripción del servicio. |

Las fichas de [sources.json](sources.json) conservan URL, publicador, consulta, hash de versión, periodo, vigencia, procedencia local y razón. Las fechas del adjunto WordPress no se usan como publicación o vigencia del contenido. Todos mantienen `review_pending`; `pilot` significa selección técnica para experimentar. Faltan fuentes de servicios como biblioteca o titulación con contenido pertinente verificado. El banco no representa todo el catálogo ni acredita información vigente.

## Casos y revisión

[cases.jsonl](cases.jsonl) tiene 12 preguntas positivas con hash, página PDF numerada desde 1, localización y cita breve cotejada; cuatro controles cubren fecha futura, horario de biblioteca ausente, calificaciones privadas y ubicación interior sin evidencia. Las páginas usadas para las respuestas se inspeccionaron visualmente y se comprobó su texto con Poppler 26.08.0. Fue revisión técnica del agente, no aprobación humana o institucional. Las otras páginas se conservan como contexto y deben revisarse antes de ampliar su uso.

Todos los positivos son **desarrollo**. No son una nueva reserva independiente: varias fuentes ya aparecen en evaluaciones previas. No se modificó el banco anterior ni se ajustó aquí un modelo. La coincidencia textual de una cita en una página no sustituye calificar la respuesta completa.

## Reproducir los insumos

Sin nuevas dependencias Python; requiere `pdftotext` de Poppler. Desde la raíz, con el inventario en `runtime/pdf-selection/catalog.json`:

```bash
python scripts/collect_public_pdfs.py --reuse-catalog --output runtime/pdf-selection --ids 45347,42883,40798,39771 --include '.*' --max-pdfs 4
python scripts/prepare_pdf_pilot.py --output runtime/pdf-selection/frozen
```

El primer comando limita la selección a IDs explícitos y conserva las exclusiones y controles del descargador. Si falta el inventario, obtenerlo con `python scripts/collect_public_pdfs.py --catalog-only --output runtime/pdf-selection`. Consultar la [guía de descarga](../../../docs/operations/public-pdf-collection.md) si hace falta un intermedio TLS: no desactivar su verificación. El intermedio comprobado en esta sesión permanece local.

El segundo comando opera **sin red**: comprueba los cuatro hashes originales, extrae 18 páginas y verifica las citas de los casos. Guarda fuentes, casos, páginas, versión del extractor y hashes en una instantánea local. Rechaza originales alterados, referencias incorrectas o un destino ya existente. Para repetir usa otro `--output`; conserva las instantáneas usadas por evaluaciones. Si cambian los bytes remotos, revisar la nueva versión antes de actualizar las referencias.

Los originales, inventario, cola y textos están en `runtime/`, fuera de Git. Otro clon debe recuperar sus originales y comprobar hashes; clonar no los descarga. Las condiciones de redistribución siguen sin verificar.

## Paso siguiente: embeddings

Actualización local posterior: se ejecutó la [comparación piloto Qwen3/BGE-M3](../../reports/embedding-pilot-2026-11-23.md) con 36 fragmentos comunes. Los requisitos siguientes describen su preparación; la ejecución acotada no equivale a evaluación del catálogo completo ni aceptación de M3.

La preparación inicial congeló originales y casos; el ensayo posterior conservó esos insumos. Poppler aporta texto base de comprobación y no reemplaza a Docling en el producto. En cualquier comparación, preparar y cotejar una única extracción y fragmentación; guardar configuración y hashes y mantenerlos fijos. Los calendarios pendientes no deben aportar preguntas puntuables de fechas hasta resolver OCR y estructura visual.

Comparar recuperación léxica, vectorial e híbrida con iguales top-k y filtros; medir evidencia completa, citas, errores de periodo, tiempo del embedding separado de búsqueda y memoria. Mantener el modelo de respuesta fijo o fuera del ensayo. Cada modelo necesita su índice experimental separado, sin mezclar vectores ni alterar el catálogo operativo. Una evaluación independiente requerirá otros casos reservados, no reutilizar estos como reserva.
