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


## Actualización 0.8 — 2026-12-04

Base de código inspeccionada: `origin/main`, commit `93c6629d7c7b17779f44b39a655a4b85818b1ebf`.
Incluye los incrementos integrados desde `a831fb2`: PR #31 (`codex/kiosk-ui-quick-wins`),
PR #33 (`codex/readme-installation`), entrada local por micrófono (`codex/local-microphone-input`)
y PR #34 (`feat/kiosk-rag-voice-web-improvements`).

### Fuentes revisadas en `main` (`93c6629`)

| Afirmación actualizada | Archivo del proyecto inspeccionado |
|---|---|
| Respuestas retenidas (32) y lectura segmentada (900 caracteres) | `docs/decisions/0022-session-response-playback.md`; `docs/reviews/kiosk-ui-quick-wins.md` |
| Fases de consulta y presencia/inactividad (150 s total, 30 s aviso «¿Sigues ahí?») | `docs/decisions/0023-query-phases-and-visitor-presence.md`; `config/kiosk.example.json` |
| Recuperación limpia tras recargar la pestaña | `docs/decisions/0024-reload-session-recovery.md` |
| Dictado local por micrófono con Whisper base (`faster-whisper`), 15 s captura, revisión obligatoria | `docs/decisions/0025-local-microphone-input.md`; `tools/speech-input/PROVENANCE.md`; `evaluation/reports/speech-input-2026-12-03.md` |
| Instalador unificado Linux/Windows con hashes verificados | `docs/operations/installation.md`; `docs/reviews/readme-installation.md` |
| Trabajador persistente Kokoro, caché de saludos, mezclas en español y normalización de texto hablado | commit `c168786`; `config/kiosk.example.json` |
| Detección ampliada de oferta educativa, caché de comprobaciones Ollama, turnos multipregunta y validación de embeddings en caché | commits `d39195e`, `e4b8945` |
| Preferencia de confirmación de enlaces externos por sesión y verificación CI | commits `9f0c576`, `5723259`, `e4b8945`; `.github/workflows/ci.yml` |
| Verificaciones técnicas reales en Linux (38 PDF, OCR, 4 perfiles Kokoro; frase sintética Whisper) y pendientes | `ROADMAP.md`; `evaluation/reports/speech-input-2026-12-03.md` |

### Verificación ejecutada el 4 de diciembre de 2026 sobre `93c6629`

Entorno: Linux, `uv 0.13.6`, CPython 3.14.9, Node.js, Chromium (`/usr/bin/brave`).
Logs guardados en `runtime/project-report/verification-current/`:

- `uv run --locked --offline python -m unittest discover -s tests/unit`: **133 aprobadas** (0 fallidas, 0 omitidas).
- `uv run --locked --offline python -m unittest discover -s tests/integration`: **50 aprobadas** (0 fallidas, 0 omitidas).
- `uv run --locked --offline python -c "import apps.backend.server, apps.knowledge_admin.server, deploy.run_kiosk, ingestion.pdf_rag_ingest"`: **OK**.
- `node --test tests/e2e/voice_input.test.mjs tests/e2e/voice_input_controls.test.mjs`: **13 aprobadas** (0 fallidas, 0 omitidas).
- `node --check` sobre `apps/kiosk/*.js`: **OK**.
- `KIOSK_CHROMIUM=/usr/bin/brave KIOSK_EXPECT_AVATAR=1 node tests/e2e/kiosk.mjs`: **OK** (1920×1080 y 390×844, personajes reales, historial y galería).
- `KIOSK_CHROMIUM=/usr/bin/brave node tests/e2e/speech_input.mjs`: **OK** (dispositivo sintético, borrador revisable, pistas detenidas, recuperación tras denegación y envío explícito).
- `KIOSK_CHROMIUM=/usr/bin/brave node tests/e2e/external_link_session.mjs`: **OK** (preferencia por sesión, reinicio en nueva consulta, sin tráfico externo).
- `KIOSK_CHROMIUM=/usr/bin/brave node tests/e2e/knowledge_admin.mjs`: **OK** (identidad, filtros, carga múltiple, arrastre, eliminación, duplicados y vista móvil).

### Recursos visuales actualizados

- `assets/kiosk-architecture.svg` y `assets/kiosk-architecture.pdf` (generado con `rsvg-convert -f pdf`): añade el bloque local `Whisper · STT` conectado bidireccionalmente con `Kiosco /` en loopback.
- `assets/kiosk-conversation.png`: actualizado a partir de `docs/media/kiosk-desktop.png` de `main` (`93c6629`), captura aportada por el usuario el 3 de diciembre de 2026 con Jaguar chibi hablando, respuesta de oferta educativa, controles de audio/copia/fuentes y caja de entrada con botón de micrófono.
- `assets/admin-content.png`: incorporado desde `docs/media/admin-content.png` de `main` (`93c6629`), captura aportada por el usuario el 3 de diciembre de 2026 con la vista comparativa del PDF original y los bloques extraídos.
- `assets/kiosk-local.png`: retirado por corresponder a una pantalla preliminar anterior al rediseño del compositor y sin catálogo cargado.
- `assets/character-gallery.png`: conservado; muestra los cuatro personajes vigentes del catálogo.


## Actualización 0.9 — 2026-12-04 (reestructuración arquitectónica)

Por indicación del usuario, se reestructuró el reporte para centrarlo en la
arquitectura web, el funcionamiento del RAG, los *guardrails*, el *system prompt*,
las herramientas reales de este equipo y la guía de ejecución, retirando del PDF
las secciones de conteo de pruebas unitarias/HTTP/Chromium/CI.

### Evidencia adicional inspeccionada en este equipo y en `origin/main`

| Afirmación incorporada | Fuente inspeccionada |
|---|---|
| Modelo LLM configurado en este sistema (`qwen2.5:32b` y digest SHA-256) e inactividad de 300 s | `.env` local y `ollama list` |
| Versiones fijadas de herramientas (`aiohttp 3.14.5`, `jsonschema 4.26.0`, `uv 0.13.6`, `docling 2.139.0`, `kokoro-onnx 0.6.1`, `faster-whisper 1.2.1`, `@livliv-dev/player 0.5.1`) | `pyproject.toml`, `tools/*/pyproject.toml`, `assets/presentation/package.json` en `origin/main` |
| Arquitectura web, rutas HTTP, CSP, `Permissions-Policy`, verificación de `Host`/`Origin` y entrega de JSON/WAV | `apps/backend/server.py`, `apps/kiosk/*` en `origin/main` |
| *System prompt* extractivo y esquema JSON de `picks`/`status` | `prompts/answer-selection.txt`, `apps/backend/conversation.py` en `origin/main` |
| Etapa 2 de composición con hechos inmutables (`COMPOSITION_SCHEMA`) | `apps/backend/personalities.py` en `origin/main` |
| Guardrails de privacidad, anti-inyección, `public_query` y prevención SSRF (`public_url`) | `apps/backend/conversation.py`, `apps/backend/web_search.py`, `apps/backend/ollama.py` en `origin/main` |
| Procedimiento de instalación y ejecución Linux/Windows | `README.md`, `docs/operations/installation.md` en `origin/main` |


## Actualización 1.0 — 2026-12-06 (PR #36: Gemma 3 4B, redacción fundamentada, trámites y riesgos personales)

Base de código inspeccionada: `origin/codex/grounded-upv-assistant` (PR #36, commit
`7f8b9b7`) y configuración local `.env` / `ollama list` con `gemma3:4b`.

### Evidencia inspeccionada en PR #36 y configuración local

| Afirmación actualizada | Fuente inspeccionada |
|---|---|
| Modelo local vigente `gemma3:4b` (digest `68ceab7e...`, ~3.4 GB) y `qwen3-embedding:0.6b-q8_0` | `.env` local y `ollama list` |
| Redacción fundamentada con IDs verificados, verificación determinista + semántica, alternativa local y `think:false` | `docs/decisions/0026-grounded-assistant-and-safety.md` (PR #36) |
| Orden de precedencia, alcance UPV, perfiles docentes/materias y aclaración de siglas desconocidas (`CAI`) | `docs/decisions/0026-grounded-assistant-and-safety.md` (PR #36) |
| Ruta local prioritaria ante riesgos personales, lectura automática respetando silencio/detener y `X-Kiosk-Response-Kind` | `docs/decisions/0026-grounded-assistant-and-safety.md`; `config/safety-resources.json` (PR #36) |
| Guías de trámites por apartado en modo `verbatim`, separación constancia/kárdex/certificado y aviso de cobertura parcial | `docs/decisions/0027-source-bound-procedure-guides.md` (PR #36) |
| Antecedente de latencia de redacción con Qwen 2.5 32B (~96 s en ensayo sintético) | `docs/decisions/0026-grounded-assistant-and-safety.md` (PR #36) |
