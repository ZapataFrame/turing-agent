# README visual e instalación unificada

Verificación del 3 de diciembre de 2026 para el PR de documentación e instalación.

## Alcance

- README con cabecera, cuatro secciones SVG con variantes compactas, badges de Shields.io / Custom Icon Badges y capturas de Jaguar chibi y Mika Turing. Se conserva el diagrama de arquitectura y se explica el flujo técnico.
- Instalador unificado para preparar entornos, modelos, voces, OCR y recursos LivLiv; versiones y revisiones fijadas, descargas verificadas y reutilización de archivos correctos. `--system` prepara requisitos nativos en Debian/Ubuntu y Arch/CachyOS; los lanzadores PowerShell requieren preparar los programas del sistema por separado.
- Guías de instalación automatizada y manual; enlaces a la compilación del corpus actualizados. Procedencia de las imágenes en [recursos visuales](../media/README.md).

## Evidencia

| Comprobación | Resultado |
|---|---|
| Suite unitaria | 127 correctas; incluye 8 pruebas del instalador sobre plan sin efectos, descarga, preservación de archivos, modelos distintos y ciclo de vida de Ollama. |
| Suite HTTP | 45 correctas en la base actual de main; motores y síntesis simulados. |
| Dependencias e imports | `uv sync --locked --offline` y los cuatro imports de CONTRIBUTING correctos. |
| Sintaxis y comandos | `bash -n`, `sh -n`, plan y ayuda del instalador y ayuda del arranque correctos. |
| Enlaces y SVG | Rutas y anclas de cuatro Markdown, nueve SVG locales y `git diff --check` sin errores. |
| Renderizador de GitHub | `POST /markdown`, modo GFM: 14 imágenes, cuatro elementos picture, dos tablas y desplegable Windows conservados. |
| Presentación | HTML devuelto por GitHub inspeccionado localmente en escritorio (1280 px) y móvil (390 px): todas las imágenes cargadas, incluidos los badges mediante Camo; sin desbordamiento horizontal y con cabeceras compactas en móvil. |
| Bootstrap de uv | Instalación aislada de uv 0.13.6 y versión comprobadas; scripts oficiales de GitHub Releases con SHA-256 fijados. |
| Diagnóstico local | `--check` detectó datos OCR españoles distintos del hash fijado; no se sustituyeron. Esto no demuestra que el OCR existente esté averiado. |

Logs y capturas locales en `runtime/readme-design/` y `runtime/readme-refinement/`. La revisión del HTML de GitHub usa CSS local y no equivale a una captura del README publicado.

## Límites de la validación

No se ejecutó `--system` ni se probó una instalación completa en un equipo limpio. No se recompiló, importó o activó corpus para verificar el instalador, ni se sustituyeron credenciales, configuración o modelos del kiosco habitual. Las capturas usan personajes y Ollama reales en una instancia aislada; no certifican vigencia institucional ni voz audible. Los lanzadores PowerShell tienen revisión de código; su ejecución nativa y aceptación Windows siguen pendientes.

La skill personal de README y las plantillas LaTeX de Documentos se actualizaron fuera del repositorio. No forman parte de los archivos de este PR.

## Hero, funciones y capturas aportadas por el usuario

- Conservados los dos textos del hero editados por el usuario; se sustituyó el icono por una adaptación vectorial de Jaguar chibi, con la cabeza elevada y predominante. SVG autónomo, sin imágenes externas ni scripts.
- Se completó gestión del conocimiento y búsqueda web; las funciones descritas se contrastaron con el código y las guías. La entrada por micrófono aún está deshabilitada y no se anuncia como implementada.
- Recuperadas 21 imágenes de Clipse a `~/images/kiosk-upv-clipboard-2026-12-03/`, con manifiesto de hashes y una selección documentada. Cinco copias exactas se integran en el README. No se capturó de nuevo la aplicación ni se alteró el historial.
- GitHub GFM conserva 17 imágenes, tres tablas y dos desplegables. HTML devuelto por GitHub revisado en una vista previa con CSS local a 1280 y 390 px: imágenes cargadas, cuatro cabeceras compactas en móvil y sin desbordamiento horizontal.
- Enlaces, anclas, XML, conservación de los textos y hashes de las capturas verificados; `git diff --check` correcto. Evidencia en `runtime/readme-hero/`. Corrección preparada para publicación directa en main por solicitud del usuario.
