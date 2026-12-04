# Reporte de proyecto

Documentación técnica y de arquitectura del kiosco conversacional UPV, versión
0.9, 4 de diciembre de 2026. Base de código: `main`, commit `93c6629` junto con
la configuración local vigente (`qwen2.5:32b`); rama documental
`project-report`. Todo el contenido editable está en esta carpeta.

## Organización

- `main.tex`: datos de portada y orden del documento.
- `style.tex`, `cover.tex`, `assets/`: presentación, capturas, diagrama y logotipos.
- `sections/`:
  - `00-summary.tex`: resumen ejecutivo.
  - `01-introduction.tex`, `02-project-context.tex`, `03-problem.tex`,
    `04-technical-foundations.tex`: contexto, objetivos y fundamentos RAG.
  - `05-web-architecture.tex`: arquitectura de la aplicación web (`aiohttp`,
    módulos ES, endpoints y ciclo HTTP de peticiones/respuestas/audio).
  - `06-system-design.tex`: funcionamiento del RAG y tabla de herramientas y
    modelos reales del sistema (`Qwen 2.5 32B`, `Qwen3 Embedding 0.6B`,
    `Whisper base`, `Kokoro ONNX`, `Docling`, `Tesseract`, `LivLiv`).
  - `07-guardrails-prompts.tex`: diseño del *system prompt* en dos etapas
    (selección extractiva JSON + composición con hechos inmutables) y cuatro
    capas de *guardrails*.
  - `08-interface.tex`: interfaz vigente, galería de personajes y portal `/admin/`.
  - `09-execution.tex`: guía práctica de instalación, configuración `.env` y
    arranque en Linux y Windows.
  - `10-status.tex`, `11-conclusions.tex`: estado actual, hallazgos, próximos
    pasos y conclusiones.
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

## Cambios en versión 0.9 (4 de diciembre de 2026)

- Se retiraron las secciones y tablas de pruebas unitarias, integración HTTP,
  Chromium y CI del cuerpo del reporte para centrarlo en arquitectura,
  funcionamiento y ejecución (la trazabilidad interna se conserva en `evidence/`).
- Se añadió la sección **Arquitectura de la aplicación web** (`05-web-architecture.tex`)
  y el diagrama `figures/web-flow.tex`, explicando la estructura cliente-servidor
  y cómo se envían las consultas, fases, respuestas JSON con citas y audio WAV
  segmentado.
- Se actualizaron las herramientas y diagramas al entorno vigente del sistema,
  incluyendo `Qwen 2.5 32B` (`qwen2.5:32b`) en Ollama en lugar de `Phi-4 Mini`,
  junto con las versiones exactas de `aiohttp`, `Docling`, `faster-whisper`,
  `Kokoro ONNX`, `LivLiv Player` y `uv`.
- Se añadió la sección **Guardrails y diseño del System Prompt**
  (`07-guardrails-prompts.tex`) detallando el prompt extractivo, el esquema JSON,
  la composición con hechos inmutables y las cuatro capas de seguridad.
- Se añadió la sección **Instalación y ejecución del proyecto** (`09-execution.tex`)
  con los pasos completos para preparar, configurar y arrancar el kiosco.
