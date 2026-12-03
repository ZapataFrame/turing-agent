# Kiosco UPV

Asistente para orientar sobre la Universidad Politécnica de Victoria. Escribe una pregunta o pulsa el micrófono para empezar a dictarla y vuelve a pulsarlo al terminar. Se transcribe en la caja: revisa el texto y pulsa la flecha para consultar las fuentes de la respuesta. Jaguar chibi y los demás personajes pueden leerla en voz alta.

[Arranque diario](#arranque-diario) · [Instalación](#instalar-desde-cero) · [Arquitectura](#cómo-funciona) · [Compilar el corpus](#compilar-e-importar-el-corpus)

[![Kiosco UPV con Jaguar chibi y una respuesta sobre Ingeniería Mecatrónica que cita la primera página del PDF](docs/media/kiosk-desktop.png)](docs/media/kiosk-desktop.png)

*Una consulta al corpus del prototipo, con el panel de citas abierto y un enlace a la página del PDF.*

## Arranque diario

```bash
./start-kiosk.sh
```

En PowerShell usa el módulo del supervisor.

```powershell
uv run --locked --offline python -m deploy.run_kiosk
```

Abre [el kiosco](http://127.0.0.1:8765/) o [el portal de administración](http://127.0.0.1:8765/admin/). Para configurar la contraseña de administración por primera vez, añade `--set-admin-password` al comando o define `UPV_RAG_ADMIN_PASSWORD` en `.env` (12–1024 caracteres). Ctrl+C detiene los procesos iniciados por el supervisor.

El repositorio trae un [perfil común para Linux y Windows](config/kiosk.example.json). Para personalizarlo, copia ese archivo a `runtime/kiosk.json` o pasa `--config RUTA`. Si ya tienes un JSON antiguo, guarda una copia privada y traslada sus ajustes vigentes al ejemplo actual. Puedes arrancar directamente con `--config config/kiosk.example.json`. El [ejemplo de variables](.env.example) documenta las opciones y credenciales.

Tras **2 minutos de inactividad** aparece el aviso y comienza una **cuenta regresiva de 30 segundos**; la sesión se cierra a los 2 minutos y 30 segundos si no hay actividad. En `runtime/kiosk.json`, `idle_timeout_seconds` fija el plazo total hasta el cierre (150) e `idle_warning_seconds` la duración del aviso (30). El tiempo previo al aviso es la diferencia entre ambos. También se pueden definir `UPV_KIOSK_IDLE_TIMEOUT_SECONDS` y `UPV_KIOSK_IDLE_WARNING_SECONDS` en `.env`; reinicia el supervisor para aplicar cambios. La ventana del aviso se limita al plazo total si este es menor. Las consultas usan `UPV_KIOSK_REQUEST_TIMEOUT_SECONDS=0`, con **Detener**, **Nueva consulta** y **Terminar sesión** disponibles durante el procesamiento. Los PDFs activos se citan con enlaces a página. La orientación general del campus incluye la ficha del SIC y un mapa externo.

## Cómo funciona

El navegador presenta el personaje con LivLiv y reproduce la voz local de Kokoro ONNX. El servidor consulta los PDF activos y verifica las citas antes de responder. Si habilitas Tavily, el kiosco puede consultar páginas públicas cuando la evidencia local es insuficiente.

[![Mapa del kiosco con Visitante y Operador, sus interfaces, los modelos Phi-4 Mini y Qwen3 Embedding separados y Tavily como conexión opcional](docs/media/kiosk-architecture.svg)](docs/media/kiosk-architecture.svg)

1. **Preparar el catálogo.** Docling extrae bloques y tablas. Tesseract recupera texto de páginas que lo necesitan. Qwen3 Embedding genera los vectores y SQLite guarda el índice FTS5, los vectores y el catálogo de originales.
2. **Resolver la pregunta.** El servidor mantiene el contexto de la sesión y busca en los documentos activos. Puede leer campos explícitos o pedir a Phi-4 Mini que seleccione pasajes en Ollama.
3. **Presentar la respuesta.** El kiosco muestra el texto y las páginas citadas. Kokoro genera audio en memoria y LivLiv anima al personaje. [Flujo técnico y límites](docs/architecture/unified-knowledge-workflow.md)

## Instalar desde cero

Instala Git con Git LFS, Node.js con npm, uv 0.13.6, Ollama, Poppler (`pdftotext`, `pdftoppm`, `pdfinfo`, `pdffonts`), Tesseract y FFmpeg con el filtro `rubberband`. Para regenerar el corpus, instala XeLaTeX con los paquetes de la plantilla y las fuentes Open Sans y Liberation Mono. La preparación inicial descarga paquetes, personajes y modelos. [Instalación de uv](https://docs.astral.sh/uv/getting-started/installation/) · [Ollama para Linux](https://docs.ollama.com/linux) · [Ollama para Windows](https://docs.ollama.com/windows) · [Filtro rubberband](https://ffmpeg.org/ffmpeg-filters.html#rubberband)

En Linux usa el gestor de paquetes de tu distribución para Poppler, Tesseract, FFmpeg y TeX Live. En Windows instala las versiones nativas y añade sus binarios a `PATH`. Desde PowerShell, comprueba las rutas con `Get-Command uv, ollama, npm.cmd, pdftotext, pdftoppm, tesseract, ffmpeg`. La compilación del corpus usa Bash y XeLaTeX. Puedes ejecutarla desde WSL en el mismo checkout, con TeX Live, Poppler y las fuentes instaladas en WSL. La instalación y aceptación en Windows siguen pendientes.

Ejecuta estos comandos desde la raíz del clon en Bash o PowerShell.

```text
git lfs install --local
git lfs pull --include="assets/presentation/avatars/**"
npm ci --prefix assets/avatars --ignore-scripts --no-audit --no-fund
uv sync --locked
uv sync --project tools/pdf-ingestion --locked --python 3.13
uv sync --project tools/kokoro-voice --locked
ollama pull phi4-mini:latest
ollama pull qwen3-embedding:0.6b-q8_0
```

Usa `npm.cmd` si PowerShell restringe los scripts. Inicia Ollama en loopback si aún no está activo. Estos son los digests SHA-256 de los modelos probados, consultables en `http://127.0.0.1:11434/api/tags`. El lanzador verifica el digest de Phi-4 Mini configurado y el catálogo coteja la identidad de los embeddings con su generación activa.

| Modelo | Digest SHA-256 |
| --- | --- |
| `phi4-mini:latest` | `78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753` |
| `qwen3-embedding:0.6b-q8_0` | `ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d` |

Completa una vez la descarga de [pesos Docling, tokenizador Qwen3 y datos de OCR](docs/operations/local-pdf-rag.md#preparar-los-artefactos-de-ingesta).

### Descargar y verificar Kokoro

Descarga ambos archivos en `runtime/voices/kokoro/`. Estos comandos usan `curl` y `sha256sum` en Linux. En PowerShell, crea el directorio con `New-Item -ItemType Directory -Force runtime/voices/kokoro`, usa `curl.exe` y calcula los hashes con `Get-FileHash runtime/voices/kokoro/* -Algorithm SHA256`. [Publicación oficial de pesos ONNX](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0)

```bash
mkdir -p runtime/voices/kokoro
curl -fL https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx -o runtime/voices/kokoro/kokoro-v1.0.onnx
curl -fL https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin -o runtime/voices/kokoro/voices-v1.0.bin
sha256sum runtime/voices/kokoro/kokoro-v1.0.onnx runtime/voices/kokoro/voices-v1.0.bin
```

| Archivo | SHA-256 esperado |
| --- | --- |
| `kokoro-v1.0.onnx` | `7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5` |
| `voices-v1.0.bin` | `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d` |

### Compilar e importar el corpus

El prototipo conserva 38 fuentes LaTeX y su control de procedencia. Compila desde Bash, y ejecuta el manifiesto y la importación con el Python del kiosco desde la raíz del checkout.

```bash
bash .agents/skills/upv-official-rag-docs/scripts/build_and_verify.sh
uv run --locked --offline python scripts/prepare_prototype_manifest.py
uv run --locked --offline python -m ingestion.pdf_rag_ingest import-manifest runtime/rag-pdfs/prototype-manifest.jsonl --report runtime/prototype-import-report.json
```

El manifiesto encola el lote en `runtime/rag-operational/`. El trabajador procesa y publica las versiones elegibles al arrancar. Comprueba **Lotes** y **Documentos** en `/admin/`. Al usar un catálogo personalizado, señala el mismo directorio con `--root RUTA_CATALOGO` antes de `import-manifest`. [Procedencia y edición del corpus](docs/rag-sources/README.md)

## Guías del proyecto

- [Arranque, voz y personajes](docs/operations/local-kiosk.md)
- [Ingesta PDF, OCR y administración](docs/operations/local-pdf-rag.md)
- [Tavily opcional y privacidad](docs/operations/tavily-web-search.md)
- [Arquitectura](docs/architecture/unified-knowledge-workflow.md) · [Pruebas](CONTRIBUTING.md) · [Roadmap](ROADMAP.md)
