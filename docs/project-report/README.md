# Reporte de proyecto

Documentación técnica y de arquitectura del kiosco conversacional UPV, versión
1.0, 6 de diciembre de 2026. Base de código: `codex/grounded-upv-assistant`
(PR #36, commit `7f8b9b7`) junto con la configuración local vigente
(`gemma3:4b`); rama documental `project-report`. Todo el contenido editable está
en esta carpeta.

## Organización

- `main.tex`: datos de portada y orden del documento.
- `style.tex`, `cover.tex`, `assets/`: presentación editorial UPV, capturas, diagrama y logotipos.
- `sections/`:
  - `00-summary.tex`: resumen ejecutivo.
  - `01-introduction.tex`, `02-project-context.tex`, `03-problem.tex`,
    `04-technical-foundations.tex`: contexto, objetivos y fundamentos RAG.
  - `05-web-architecture.tex`: arquitectura de la aplicación web (`aiohttp`,
    módulos ES, endpoints, cabecera `X-Kiosk-Response-Kind` y ciclo HTTP de
    peticiones/respuestas/audio).
  - `06-system-design.tex`: funcionamiento del RAG, guías literales de trámites,
    docentes/materias/siglas y tabla de herramientas y modelos reales del
    sistema (`Gemma 3 4B`, `Qwen3 Embedding 0.6B`, `Whisper base`, `Kokoro ONNX`,
    `Docling`, `Tesseract`, `LivLiv`).
  - `07-guardrails-prompts.tex`: diseño del *system prompt*, redacción
    fundamentada con doble verificación y alternativa local, orden de prioridad,
    ruta local ante riesgos personales y cinco capas de *guardrails*.
  - `08-interface.tex`: interfaz vigente, galería de personajes y portal `/admin/`.
  - `09-execution.tex`: guía práctica de instalación, configuración `.env` con
    `gemma3:4b` y arranque en Linux y Windows.
  - `10-status.tex`, `11-conclusions.tex`: tabla de qué hace y qué no hace el
    sistema, hallazgos, próximos pasos y conclusiones.
- `figures/`: diagramas de arquitectura general, flujo web y flujo RAG en TikZ.
- `evidence/`: trazabilidad técnica de respaldo del documento.
- `build.sh`: compilación local con XeLaTeX.

## Compilación

Requiere XeLaTeX y los paquetes declarados en `style.tex`, incluidos Babel español,
fontspec, TikZ, listings, longtable y amsmath. Desde la raíz:

```bash
bash docs/project-report/build.sh
```

Salida: `docs/project-report/project-report.pdf`, junto a `build.sh`. Los auxiliares
y registros de compilación permanecen en `runtime/project-report/`, fuera de Git.
El script deshabilita shell escape y ejecuta tres pasadas para resolver el índice
y las referencias internas.

## Cambios en versión 1.0 (6 de diciembre de 2026)

- Actualización del modelo de lenguaje local a `Gemma 3 4B` (`gemma3:4b`) en
  textos, tabla de herramientas, guía `.env` y diagramas (`kiosk-architecture`,
  `web-flow` y `retrieval`), manteniendo `Qwen3 Embedding 0.6B` para búsqueda.
- Incorporación de los cambios arquitectónicos de PR #36 (decisiones `0026` y
  `0027`): redacción de párrafos fundamentados con IDs verificados, doble
  verificación del borrador (determinista + semántica) con alternativa local,
  `think:false` en llamadas estructuradas a Ollama, ruta local prioritaria ante
  riesgos personales (`config/safety-resources.json` y `X-Kiosk-Response-Kind`),
  controles reforzados de alcance UPV y Tavily, guías de trámites por apartado
  en modo `verbatim`, mejoras de docentes/materias y aclaración de siglas
  desconocidas (como `CAI`).
