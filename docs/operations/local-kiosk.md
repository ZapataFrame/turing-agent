# Operación del kiosco y la presentación

El [README](../../README.md) describe la preparación y el arranque en Linux y Windows. El supervisor arranca o reutiliza Ollama en loopback, comprueba los modelos locales, precarga Phi-4 Mini e inicia el servidor y el trabajador PDF. Si ya hay un trabajador para ese catálogo, lo reutiliza. `--without-pdf-worker` sirve para mantenimiento con un catálogo ya procesado. Detén la instancia anterior para aplicar cambios.

## Configuración

Recargar la página limpia la conversación visible. La siguiente consulta sustituye la sesión anterior de esa pestaña y cancela su trabajo pendiente; solo se conservan temporalmente sus identificadores, según la [decisión 0024](../decisions/0024-reload-session-recovery.md). Si aparece un conflicto de una sesión antigua sin esos identificadores, pulsa **Reiniciar kiosco** una vez.

El [perfil del repositorio](../../config/kiosk.example.json) contiene los valores iniciales y la galería. Un `runtime/kiosk.json` local sustituye ese perfil. En el arranque ordinario, las variables no vacías de `.env` se aplican al JSON y las exportadas tienen prioridad sobre el archivo. `--config RUTA` selecciona un JSON explícito. La contraseña y la clave Tavily siempre se leen por separado.

Para actualizar un perfil anterior, usa el esquema de opciones del ejemplo vigente, traslada el catálogo, puerto y ajustes de Ollama que usabas y aplica las voces Kokoro. Guarda la copia anterior en `runtime/`. El lanzador informa campos desconocidos. Protege en Linux con `chmod 600` cualquier archivo con credenciales.

## Voz y galería

El campo de consulta integra el envío por icono: pasa de un tono suave a morado cuando hay texto y permite detener la generación en curso. El micrófono se habilita si Whisper está preparado. Pulsa con ratón, toque, Space o Enter para empezar y vuelve a pulsar para terminar; después revisa la transcripción en el campo y envíala explícitamente. Escape permite descartar la captura conservando el borrador, sin añadir otro botón. No hay escucha continua.

El envío del campo cambia a detener solo durante la generación de una respuesta. Durante una lectura conserva la flecha. El botón de escuchar de la tarjeta que se reproduce cambia a detener mientras se prepara o suena el audio y vuelve a escuchar al terminar. Se aplica también al historial y a la presentación del personaje; las demás lecturas permanecen deshabilitadas mientras hay trabajo en curso.

- La instalación fijada de Kokoro incluye la biblioteca y los datos de fonemización para `es-419`. El ejecutable Python se resuelve en `tools/kokoro-voice/.venv/bin/python` o `tools/kokoro-voice/.venv/Scripts/python.exe`. `kokoro_python` permite indicar una ubicación personalizada.
- `voice_choices` define voces simples o mezclas ponderadas y ajustes de idioma, velocidad y tono. `avatar_voices` asocia cada personaje con su perfil de voz. [Catálogo y atribuciones](../../assets/presentation/README.md)
- El perfil de Panterita emplea un tono de `1.1`. Comprueba el filtro con `ffmpeg -filters`. Un perfil con tono distinto de `1.0` requiere FFmpeg con `rubberband`. Si falla el filtrado, la reproducción informa el error y el texto queda disponible. Para desactivar el ajuste de tono, elimina `pitch` de ese perfil.
- Si falta la voz, consulta `tts_ready`, `tts_engine` y `voices` en `/api/health` y verifica el entorno y los archivos con sus hashes. El indicador comprueba la presencia del motor y los pesos. **Escuchar respuesta** permite comprobar la síntesis real.
- Si WebGL falla, el kiosco conserva el formulario, las respuestas y sus controles. Para un personaje ausente, verifica el reproductor npm y que Git LFS haya materializado el paquete. Registra los paquetes adicionales autorizados en `avatar_choices` del perfil.
- Las miniaturas se obtienen del paquete local y su caché se actualiza al cambiar o recuperar el archivo. Si el paquete aún no está disponible, el selector muestra la inicial del personaje.

## Preparar la entrada por voz

Desde la raíz, prepara una vez el entorno y los pesos fijados:

```bash
uv sync --project tools/speech-input --locked
uv run --locked --offline python scripts/prepare_speech_input.py
```

El segundo comando descarga únicamente los archivos públicos de la revisión fijada en `tools/speech-input/model.json` y comprueba tamaño y SHA-256. Para reutilizar pesos ya instalados, usa `--from-directory /ruta/al/modelo/base`. En este equipo se reutilizaron los de `halo-cortana` con sus cinco hashes verificados. No se depende de esa carpeta para ejecutar el kiosco.

Los valores predeterminados usan `tools/speech-input/.venv` y `runtime/voices/whisper-base`. `stt_python` y `stt_model` en JSON o `UPV_STT_PYTHON` y `UPV_STT_MODEL` en `.env` permiten otras rutas locales. Reinicia el servidor tras instalar o cambiar configuración y comprueba `stt_ready` en `/api/health`. La primera transcripción carga el modelo; se usa CPU/int8 y dos hilos.

El permiso se pide al pulsar el micrófono, en localhost/loopback o en un origen HTTPS permitido. La grabación dura hasta 15 segundos; al volver a pulsar se apaga el micrófono antes de transcribir. La respuesta de voz se detiene antes de capturar para evitar eco. No se envía la consulta hasta pulsar la flecha o Enter en el editor. Si no hay voz, se deniega permiso, se desconecta el dispositivo o falla el motor, se puede continuar escribiendo. Los permisos, pistas, captura y resultados tardíos se cancelan al salir de la sesión. [Decisión y límites](../decisions/0025-local-microphone-input.md) · [Procedencia](../../tools/speech-input/PROVENANCE.md).

La opción «No volver a preguntar en esta sesión» para enlaces externos solo afecta a la sesión vigente. Nueva consulta y Terminar sesión descartan esa preferencia; el siguiente enlace vuelve a pedir confirmación.
