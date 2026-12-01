# Operación del kiosco y la presentación

El [README](../../README.md) describe la preparación y el arranque en Linux y Windows. El supervisor arranca o reutiliza Ollama en loopback, comprueba los modelos locales, precarga Phi-4 Mini e inicia el servidor y el trabajador PDF. Si ya hay un trabajador para ese catálogo, lo reutiliza. `--without-pdf-worker` sirve para mantenimiento con un catálogo ya procesado. Detén la instancia anterior para aplicar cambios.

## Configuración

El [perfil del repositorio](../../config/kiosk.example.json) contiene los valores iniciales y la galería. Un `runtime/kiosk.json` local sustituye ese perfil. En el arranque ordinario, las variables no vacías de `.env` se aplican al JSON y las exportadas tienen prioridad sobre el archivo. `--config RUTA` selecciona un JSON explícito. La contraseña y la clave Tavily siempre se leen por separado.

Para actualizar un perfil anterior, usa el esquema de opciones del ejemplo vigente, traslada el catálogo, puerto y ajustes de Ollama que usabas y aplica las voces Kokoro. Guarda la copia anterior en `runtime/`. El lanzador informa campos desconocidos. Protege en Linux con `chmod 600` cualquier archivo con credenciales.

## Voz y galería

- La instalación fijada de Kokoro incluye la biblioteca y los datos de fonemización para `es-419`. El ejecutable Python se resuelve en `tools/kokoro-voice/.venv/bin/python` o `tools/kokoro-voice/.venv/Scripts/python.exe`. `kokoro_python` permite indicar una ubicación personalizada.
- `voice_choices` define voces simples o mezclas ponderadas y ajustes de idioma, velocidad y tono. `avatar_voices` asocia los perfiles y `featured_avatar_ids` fija el subconjunto destacado. Los demás personajes pueden usar la voz principal. [Catálogo y atribuciones](../../assets/presentation/README.md)
- El perfil de Panterita emplea un tono de `1.1`. Comprueba el filtro con `ffmpeg -filters`. Un perfil con tono distinto de `1.0` requiere FFmpeg con `rubberband`. Si falla el filtrado, la reproducción informa el error y el texto queda disponible. Para desactivar el ajuste de tono, elimina `pitch` de ese perfil.
- Si falta la voz, consulta `tts_ready`, `tts_engine` y `voices` en `/api/health` y verifica el entorno y los archivos con sus hashes. El indicador comprueba la presencia del motor y los pesos. **Escuchar respuesta** permite comprobar la síntesis real.
- Si WebGL falla, el kiosco conserva el formulario, las respuestas y sus controles. Para un personaje ausente, verifica el reproductor npm y que Git LFS haya materializado el paquete. Registra los paquetes adicionales autorizados en `avatar_choices` del perfil. Para mostrar la galería completa, haz doble clic en **Listo** y abre el selector.
