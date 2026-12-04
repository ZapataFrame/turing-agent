# Recursos visuales del README

- `readme/header.svg` conserva el subtítulo y la descripción ajustados por el usuario. Jaguar chibi sustituye el icono anterior: es una adaptación vectorial de su portada, encuadrada para priorizar la cabeza. El SVG contiene trazados y recorte internos; no necesita descargar ni incrustar una imagen externa. La conversión se hizo con VTracer 1.0.0, conservando la apariencia y las condiciones del personaje.
- Las cuatro cabeceras de sección y sus variantes compactas son SVG locales con la paleta violeta del kiosco. Los badges de navegación proceden de Shields.io y Custom Icon Badges.
- `characters/jaguar-chibi.webp` y `characters/mika-turing.webp` son las portadas extraídas de los paquetes propios versionados en `assets/presentation/avatars/`. Se conservan sus condiciones y atribuciones en el [catálogo de personajes](../../assets/presentation/README.md), también para la adaptación del hero.
- `kiosk-desktop.png`, `kiosk-mika.png`, `admin-documents.png`, `admin-content.png` y `admin-upload.png` son capturas aportadas por el usuario el 3 de diciembre de 2026. Se copiaron sin recortar ni modificar desde el historial del portapapeles; muestran las consultas con personajes y el panel administrativo. No se generaron nuevas capturas de la aplicación para esta revisión.
- `kiosk-architecture.svg` muestra el flujo vigente con dictado local (`Whisper · STT`), `Qwen 2.5 32B` y `Qwen3 Embedding` en Ollama, ingesta con Docling/Tesseract, presentación con Kokoro/LivLiv y respaldo web opcional con Tavily.

## Selección de las capturas

El archivo local `~/images/kiosk-upv-clipboard-2026-12-03/manifest.json` registra las 21 imágenes recuperadas, sus nombres originales, fechas, dimensiones y SHA-256. Las cinco imágenes utilizadas son copias exactas:

| Imagen del README | Archivo en la carpeta local |
|---|---|
| `kiosk-desktop.png` | `09_2026-12-03_18-47-01.png` |
| `kiosk-mika.png` | `06_2026-12-03_18-49-46.png` |
| `admin-documents.png` | `04_2026-12-03_18-50-11.png` |
| `admin-content.png` | `03_2026-12-03_18-50-25.png` |
| `admin-upload.png` | `01_2026-12-03_18-51-19.png` |

Se eligieron por mostrar funciones distintas y contenido legible. El resto conserva referencias del hero, otras expresiones de personajes, estados transitorios y pantallas anteriores; permanece en la carpeta local, fuera del repositorio.
