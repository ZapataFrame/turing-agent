# Preparación del kiosco

[README](../../README.md) · [Instalación manual y corpus](manual-installation.md)

El instalador reúne las dependencias que antes se preparaban por separado. La primera ejecución necesita Internet y puede descargar varios GB. El arranque diario continúa con `start-kiosk`; las descargas no se repiten al iniciar.

## Linux

Desde la raíz del clon:

```bash
# Ver los pasos sin modificar archivos ni descargar (necesita python3)
./setup-kiosk.sh --plan

# Preparar dependencias del sistema y del proyecto
./setup-kiosk.sh --system

# Arranque diario y alta de la contraseña local
./start-kiosk.sh --set-admin-password
```

`--system` automatiza paquetes nativos en Debian 12+/Ubuntu 24.04+ y Arch/CachyOS. Solicita `sudo` cuando es necesario; instala Git LFS, curl, Python, Node.js/npm, Poppler, Tesseract con español y FFmpeg. Si falta Ollama, descarga su instalador oficial para la versión 0.34.4, que puede crear su servicio del sistema. No actualiza un Ollama ya instalado ni ejecuta una actualización general del sistema. En Arch se necesita una base de paquetes coherente y actualizada; ante errores de repositorio realiza el mantenimiento normal del sistema antes de repetir.

Si ya tienes los programas nativos, usa simplemente `./setup-kiosk.sh`. Otras distribuciones y Windows requieren preparar esos programas siguiendo sus fuentes oficiales. Se necesita Node.js ≥18; se ha usado Node.js 22 en las comprobaciones de este proyecto. Para compilar los documentos fuente se necesitan adicionalmente XeLaTeX, Open Sans y Liberation Mono; no son requisitos para cargar PDF existentes.

El lanzador utiliza uv 0.13.6; descarga su instalador desde la publicación oficial de GitHub y comprueba un SHA-256 fijado antes de ejecutarlo. Si no está disponible en esa versión, lo instala dentro de `runtime/bootstrap/uv/`, sin cambiar el perfil de la terminal. `start-kiosk.sh` reconoce esa ubicación. Los comandos manuales con `uv` pueden sustituirlo por `runtime/bootstrap/uv/uv` si no está en PATH.

## Windows

Prepara Git con Git LFS, Node.js/npm, Ollama, Poppler, Tesseract y FFmpeg con `rubberband`, disponibles en PATH. Después, desde PowerShell:

```powershell
.\setup-kiosk.ps1
.\start-kiosk.ps1 --set-admin-password
```

Para inspeccionar pasos o recursos locales utiliza `-Plan` o `-Check` (requieren un Python disponible como `python`). La instalación ordinaria prepara Python mediante uv. Si la política de la terminal impide ejecutar scripts locales, utiliza la política autorizada para tu equipo; el instalador no la cambia globalmente. Estos lanzadores se entregan con revisión de código; la instalación nativa y aceptación en Windows siguen pendientes.

## Qué prepara

| Recurso | Procedencia y comprobación |
|---|---|
| Personajes propios | Git LFS y `git lfs fsck`; se conservan paquetes y atribuciones. |
| Reproductor LivLiv | `npm ci` con el lockfile y scripts de instalación deshabilitados. |
| Backend | Entorno Python 3.14.9 con `uv sync --locked`. |
| Ingesta PDF, voz y dictado | Entornos separados de Python 3.13 (`pdf-ingestion`, `kokoro-voice` y `speech-input`), cada uno con su lockfile. |
| Phi-4 Mini y Qwen3 Embedding | Descarga mediante Ollama en loopback y comparación de los digests probados. |
| Kokoro ONNX y voces | Descarga de la publicación `model-files-v1.0`, con SHA-256 fijados. |
| Whisper base (dictado) | Descarga de la revisión fijada en `tools/speech-input/model.json`, con SHA-256 fijados en `runtime/voices/whisper-base/`. |
| Tokenizador y Docling | Descargas `hf` en las tres revisiones del [procedimiento de ingesta](local-pdf-rag.md#preparar-los-artefactos-de-ingesta). |
| OCR español y orientación | Datos oficiales Tesseract 4.1.0, `spa` y `osd`, con SHA-256 fijados. |

Los archivos con hash correcto se reutilizan. Una descarga incompleta utiliza un archivo temporal y no sustituye un modelo anterior. Las descargas del Hub pueden reanudarse mediante su caché. Un modelo Ollama existente con otro digest detiene el proceso para evitar sustituirlo sin revisión. Si la etiqueta remota ha cambiado desde la versión probada, hay que revisar la identidad antes de continuar; no se omite la comprobación.

Durante la preparación, Ollama se inicia en `127.0.0.1:11434` solo si no responde. El instalador detiene únicamente el proceso que haya iniciado; conserva un servicio ya existente. No carga `.env`, no configura Tavily y no envía consultas ni documentos a un proveedor externo: la conexión se usa para descargar dependencias públicas.

## Comprobar y continuar

```bash
./setup-kiosk.sh --check
./start-kiosk.sh
```

`--check` no descarga ni inicia servicios. Ollama debe estar encendido para comprobar los digests. El comando revisa archivos, herramientas y entornos; no certifica una síntesis audible ni que el catálogo esté listo. Una variante local de los datos OCR puede funcionar y aun así diferir del hash fijado por el instalador.

`runtime/kiosk.json` se crea desde el ejemplo solo si falta. Un JSON existente, `.env`, las credenciales y el catálogo se conservan. El instalador no compila, importa ni activa documentos. Para un catálogo nuevo, arranca con la contraseña administrativa y carga PDF desde `/admin/`, registrando su procedencia. Para reproducir el corpus elaborado, sigue [compilación e importación](manual-installation.md#compilar-e-importar-el-corpus), con sus requisitos adicionales y la decisión 0015.

La síntesis real se comprueba con el icono del altavoz de una respuesta. Si falta una dependencia, el texto permanece disponible. Las claves Tavily y la contraseña de administración se configuran por separado; no deben versionarse.

Fuentes de las opciones usadas: [instalador de uv](https://docs.astral.sh/uv/reference/installer/), [instalación Linux de Ollama](https://docs.ollama.com/linux), [descargas con hf](https://huggingface.co/docs/huggingface_hub/guides/cli) y [datos de Tesseract](https://tesseract-ocr.github.io/tessdoc/Data-Files.html).
