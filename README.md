![Kiosco UPV](docs/media/readme/header.svg)

<div align="center">

[![Instalación](https://img.shields.io/badge/Instalaci%C3%B3n-610E61?style=for-the-badge&logo=gnubash&logoColor=white)](#instalar-desde-cero) [![Personajes](https://custom-icon-badges.demolab.com/badge/Personajes-824A91?style=for-the-badge&logo=people&logoColor=white)](#personajes) [![Capturas](https://custom-icon-badges.demolab.com/badge/Capturas-4B1753?style=for-the-badge&logo=image&logoColor=white)](#en-pantalla) [![Documentación](https://img.shields.io/badge/Documentaci%C3%B3n-7F438C?style=for-the-badge&logo=readthedocs&logoColor=white)](docs/operations/installation.md)

</div>

<a id="personajes"></a>

## <picture><source media="(max-width: 600px)" srcset="docs/media/readme/characters-small.svg"><img src="docs/media/readme/characters.svg" alt="Personajes" width="1280"></picture>
Elige el personaje y su estilo de conversación desde el selector del kiosco. Cada uno cuenta con su propia voz.

<table>
<tr><th align="center">Jaguar chibi</th><th align="center">Mika Turing</th></tr>
<tr>
<td align="center"><img src="docs/media/characters/jaguar-chibi.webp" alt="Jaguar chibi" width="300"></td>
<td align="center"><img src="docs/media/characters/mika-turing.webp" alt="Mika Turing" width="300"></td>
</tr>
<tr>
<td align="center">Cercano y juguetón.</td>
<td align="center">Orgullosa y expresiva.</td>
</tr>
</table>

<a id="en-pantalla"></a>

## <picture><source media="(max-width: 600px)" srcset="docs/media/readme/screenshots-small.svg"><img src="docs/media/readme/screenshots.svg" alt="Capturas de pantalla" width="1280"></picture>

| Jaguar chibi | Mika Turing |
|---|---|
| [![Jaguar chibi en el kiosco](docs/media/kiosk-desktop.png)](docs/media/kiosk-desktop.png) | [![Mika Turing en el kiosco](docs/media/kiosk-mika.png)](docs/media/kiosk-mika.png) |

Escribe una pregunta, pulsa el micrófono para dictarla y revisar el texto antes de enviarlo, o elige una consulta rápida. Revisa las fuentes de la respuesta y escucha su lectura con el personaje seleccionado.

- **Respuestas con fuentes:** consulta las páginas de los PDF que respaldan cada respuesta.
- **Lectura y copia:** escucha, detén o copia cualquier respuesta del historial de la sesión; también puedes silenciar la voz.
- **Control de la sesión:** cancela una consulta, empieza otra o termina la sesión.

## Gestión del conocimiento

Desde el panel de administración puedes cargar PDF, revisar su procesamiento y decidir qué documentos utiliza el asistente.

| Catálogo de documentos | PDF y contenido extraído |
|---|---|
| [![Catálogo con búsqueda y filtros por disponibilidad](docs/media/admin-documents.png)](docs/media/admin-documents.png) | [![Vista del PDF original junto al contenido extraído de cada página](docs/media/admin-content.png)](docs/media/admin-content.png) |

- **Carga por lotes:** agrega varios PDF, indica su tema y periodo y sigue el progreso del procesamiento.
- **Revisión del contenido:** busca documentos, abre el PDF original y compara sus páginas con el texto y los fragmentos extraídos.
- **Versiones y disponibilidad:** incorpora una versión nueva o deshabilita un documento para que deje de utilizarse en las respuestas.

<details>
<summary>Ver la carga de documentos</summary>

[![Carga de PDF con tema, periodo y resumen del envío](docs/media/admin-upload.png)](docs/media/admin-upload.png)

</details>

### Búsqueda en Internet

Si activas Tavily, el asistente puede buscar en páginas públicas cuando los documentos no cubren la pregunta. La respuesta incluye enlaces a las fuentes consultadas.

<a id="instalar-desde-cero"></a>

## <picture><source media="(max-width: 600px)" srcset="docs/media/readme/installation-small.svg"><img src="docs/media/readme/installation.svg" alt="Instalación" width="1280"></picture>

### 1. Instalar

En Linux, con Git instalado, abre una terminal y ejecuta:

```bash
git clone https://github.com/ZapataFrame/turing-agent.git
cd turing-agent
./setup-kiosk.sh --system
```

La primera vez necesitas Internet para descargar los programas, modelos y voces. El instalador puede pedir la contraseña de tu equipo.

### 2. Abrir el kiosco

```bash
./start-kiosk.sh --set-admin-password
```

Crea la contraseña de administración y abre [el kiosco](http://127.0.0.1:8765/). Las siguientes veces solo necesitas:

```bash
./start-kiosk.sh
```

### 3. Agregar tus documentos

Entra a [la administración](http://127.0.0.1:8765/admin/) con tu contraseña y carga los PDF públicos que quieras consultar. Cuando termine su procesamiento, vuelve al kiosco y haz una pregunta.

También puedes preparar los **38 documentos de ejemplo** incluidos en el repositorio. El instalador y el arranque del kiosco no los compilan ni los importan automáticamente.

<details>
<summary><strong>Preparar los documentos de ejemplo (corpus RAG)</strong></summary>

Después de instalar el kiosco, prepara Bash, XeLaTeX, Poppler y las fuentes Open Sans y Liberation Mono. Desde la raíz del proyecto, ejecuta:

```bash
# 1. Compilar las fuentes LaTeX a PDF
bash .agents/skills/upv-official-rag-docs/scripts/build_and_verify.sh

# 2. Crear el manifiesto con hashes y procedencia
uv run --locked --offline python scripts/prepare_prototype_manifest.py

# 3. Importar los documentos al catálogo predeterminado
uv run --locked --offline python -m ingestion.pdf_rag_ingest import-manifest runtime/rag-pdfs/prototype-manifest.jsonl --report runtime/prototype-import-report.json
```

Los PDF se generan en `runtime/rag-pdfs/` y la importación encola el lote en `runtime/rag-operational/`. Con el kiosco en ejecución, su trabajador extrae el contenido, genera los embeddings y publica las versiones elegibles. Si todavía no está abierto, ejecuta `./start-kiosk.sh`. Revisa el progreso en **Lotes** y la disponibilidad en **Documentos**, dentro de [la administración](http://127.0.0.1:8765/admin/).

Esta preparación se realiza una vez o al actualizar el corpus. En los siguientes arranques se reutiliza el catálogo existente. Los ejemplos combinan fuentes públicas, aportaciones y contenido elaborado; su procedencia se conserva en el [control del corpus](docs/rag-sources/README.md).

En Windows, la compilación puede hacerse desde WSL con sus dependencias instaladas. Si `uv` no está en el PATH y lo preparó el instalador, usa `runtime/bootstrap/uv/uv` en Linux o `runtime/bootstrap/uv/uv.exe` en Windows. Consulta la [guía manual](docs/operations/manual-installation.md#compilar-e-importar-el-corpus) para los requisitos y el uso de un catálogo personalizado.

</details>

<details>
<summary><strong>Instalar en Windows</strong></summary>

Prepara los programas indicados en la [guía de instalación](docs/operations/installation.md#windows). Después, desde la carpeta del proyecto en PowerShell:

```powershell
.\setup-kiosk.ps1
.\start-kiosk.ps1 --set-admin-password
```

Para volver a abrirlo, ejecuta `./start-kiosk.ps1`.

</details>

Si ya tienes configurada la contraseña, inicia sin `--set-admin-password`. Para revisar la instalación, consulta la [guía de instalación](docs/operations/installation.md).

<a id="cómo-funciona"></a>

## <picture><source media="(max-width: 600px)" srcset="docs/media/readme/architecture-small.svg"><img src="docs/media/readme/architecture.svg" alt="Cómo funciona" width="1280"></picture>

[![Arquitectura del kiosco: consulta, administración PDF, modelos locales y presentación](docs/media/kiosk-architecture.svg)](docs/media/kiosk-architecture.svg)

1. **Prepara los documentos.** Docling extrae texto y tablas; Tesseract reconoce las páginas escaneadas. Qwen3 Embedding convierte los fragmentos en vectores y SQLite conserva el catálogo y el índice de búsqueda.
2. **Resuelve la consulta.** Si dictas por micrófono, Whisper transcribe el audio localmente para revisar el borrador antes de enviarlo. El servidor aplica controles de seguridad personal, privacidad y alcance UPV, combina búsqueda por palabras y similitud de vectores, lee guías literales de trámites o campos documentados, o usa Gemma 3 4B (u otro modelo local configurado en Ollama) para redactar párrafos fundamentados con verificación automática y citas validadas.
3. **Presenta la respuesta.** El navegador muestra el texto y sus fuentes. Kokoro ONNX genera la voz en memoria y LivLiv anima al personaje.

Tavily permite consultar páginas públicas cuando falta información en los PDF y la búsqueda web está activada. [Ver el flujo técnico](docs/architecture/unified-knowledge-workflow.md).
