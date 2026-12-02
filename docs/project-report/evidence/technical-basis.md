# Base técnica del avance 0.2

Corte: 2026-11-30. Commit de aplicación inspeccionado: ce574f4bb52e23b86a950f9a94406ca75d23ad28.
Registro de trabajo para mantener el reporte; no es una bibliografía externa.

| Afirmación | Archivo del proyecto que se inspeccionó |
|---|---|
| Alcance actual texto/TTS y separación de preparación/operación | README.md; docs/decisions/0014-text-input-spoken-output.md |
| Política de corpus y diferencia con filtros operativos | docs/decisions/0015-prototype-document-corpus.md; ingestion/pdf_rag_store.py |
| Ingesta, límites, tokenización y OCR | ingestion/pdf_rag_ingest.py |
| Tablas SQLite, coseno, FTS5, pesos y RRF | ingestion/pdf_rag_store.py |
| Presupuestos, anclas y vecinos | apps/backend/pdf_knowledge.py |
| BM25 JSON y fórmula | ingestion/index.py |
| Segmentos, picks, referencias, rutas de respuesta | apps/backend/conversation.py; apps/backend/answer_facts.py; apps/backend/public_references.py |
| Contexto acotado y turnos | apps/backend/query_context.py; apps/backend/sessions.py |
| Parámetros y digest de lector | apps/backend/ollama.py; config/kiosk.example.json |
| Versiones de herramientas | pyproject.toml; tools/pdf-ingestion/pyproject.toml; tools/neural-voice/pyproject.toml; assets/avatars/package.json |
| Voz y personajes | apps/backend/voice.py; assets/presentation/README.md; config/characters-voices.windows.example.json |
| 188 PDF, 4201 fragmentos y medición estable | evaluation/reports/local-pdf-rag-execution.md |
| 183 PDF, 3796 fragmentos y 5/12 a 12/12 turnos | evaluation/reports/rag-conversation-validation.md |
| 38 documentos y 177 páginas, sin integración implícita | evaluation/reports/rag-source-consolidation-2026-11-27.md |
| Umbrales propuestos, no logrados universalmente | docs/decisions/0012-local-pdf-rag.md |
| Hardware candidato y aceptación pendiente | ROADMAP.md |

## Verificación nueva

Se antepuso `UV_CACHE_DIR=runtime/cache/uv` y se utilizó
`runtime/qa-bootstrap/bin/uv`, versión fijada por el proyecto, para ejecutar
los tres comandos de CONTRIBUTING.md reproducidos en el apéndice.

- Unitarias: 91 casos, 90 aprobados, una omitida por falta de `espeak-ng` en PATH.
- Integración: 29 aprobados, modelos simulados y catálogos temporales.
- Artefactos: 10 esquemas; 33 casos contractuales; 10 documentos; 15 entidades;
  5 relaciones; 22 casos. 0 revisiones aprobadas, 10 pendientes; 0 capturas comprobadas.
- Códigos de salida: cero en los tres comandos.
- Logs: runtime/project-report/verification/{unit,integration,artifacts}.log y status.txt.

No se actualizaron modelos, corpus, estado administrativo ni código de aplicación.
Los números de los informes históricos se presentan expresamente como antecedentes,
no como un nuevo inventario o una medición repetida.

## Actualización 0.3 — 2026-12-01

Base actual: 47757fd. Se actualizaron procedencia synthetic_demo con manifiesto,
planificación por campos, lectura académica, caché por generación, contexto de
aclaraciones, accesos rápidos sobre corpus e inactividad de 300 segundos.
Sustento adicional: decisión 0016; query_plan.py; academic_queries.py; informes
general-retrieval-fix-2026-11-28.md, quick-corpus-routing-2026-11-28.md y
embedding-pilot-2026-11-23.md. El piloto BGE-M3 se distingue del modelo operativo.

Comprobación nueva con .venv/bin/python: 125 unitarias (124 aprobadas, una omitida),
28 de integración aprobadas y artefactos correctos. Registros en
runtime/project-report/verification-main/. El ejecutable anterior de uv no estaba
disponible; se utilizó el entorno Python existente sin instalar dependencias.
Los registros anteriores de este archivo permanecen como antecedentes.

## Revisión del pull del 1 de diciembre de 2026

Se integró `origin/main` mediante fast-forward de `47757fd` a `a831fb2` en
`codex/project-report`, sin crear commits ni publicar. Incluye PR 26, 27 y 28.

Impacto identificado para la siguiente actualización del contenido:

- Kokoro ONNX reemplaza a Piper y eSpeak como motor de voz vigente.
- Tavily incorpora búsqueda pública opcional, desactivada por defecto, ante
  falta de cobertura documental. No se activa por errores del índice o modelo.
- El catálogo de presentación conserva cuatro personajes propios.
- El tiempo máximo de consulta pasa a cero (sin límite automático), manteniendo
  cancelación manual y cinco minutos de inactividad.
- Se retiran el índice JSON histórico, el comprobador M1 y varios informes y
  pruebas anteriores. Sus resultados siguen vinculados al commit histórico.
- El roadmap registra comprobaciones en Linux, 38 PDF activos en catálogo
  aislado, OCR y cuatro perfiles Kokoro; son resultados reportados por main,
  no pruebas ejecutadas de nuevo durante esta edición.

Fuentes revisadas: README, ROADMAP, AGENTS, decisión 0018, diferencias de
.env.example y lista de cambios entre ambas revisiones. El cuerpo del reporte
conserva explícitamente el corte `47757fd`; este análisis no lo presenta como
actualizado a `a831fb2`.

El PDF ahora se entrega en `docs/project-report/project-report.pdf`, junto al
script; los auxiliares permanecen en runtime. Se agregaron los cinco integrantes
proporcionados por el usuario a la portada y a los metadatos del PDF.

## Incorporación visual, versión 0.5

Se actualizó la descripción a a831fb2: Kokoro, Tavily opcional y cuatro personajes.
Las cifras de pruebas siguen atribuidas a 47757fd, sin nuevas suites.
Se inició apps.backend.server con config/kiosk.example.json en loopback:8765.
Health indicó avatar_ready=true; ollama_ready, evidence_ready y tts_ready=false;
web_search_enabled=false. No se activaron proveedores ni se simularon respuestas.

- assets/kiosk-local.png y character-gallery.png: capturas Chromium locales.
- assets/kiosk-conversation.png: copia de docs/media/kiosk-desktop.png de main.
- assets/kiosk-architecture.pdf: conversión vectorial con Inkscape del SVG
  docs/media/kiosk-architecture.svg de main.

Las imágenes del repositorio no acreditan una consulta ejecutada en esta PC.

## Reestructuración visual

Se reorganizó la portada, se redujeron los logotipos del encabezado y se
aplicaron títulos de sección en el color institucional. El cuerpo mantiene
Manrope a 11 puntos, con interlineado 1.18 y menos espacio entre párrafos.
Las secciones ya no fuerzan páginas nuevas; las unidades de imagen, explicación
y pie se conservan juntas. No se añadieron resultados ni atribuciones.
