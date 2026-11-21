# Preparación, arranque y reversión local

Instala CPython 3.14.9 y uv 0.13.6. El lockfile fija las dependencias del backend. El entorno observado tiene Ollama 0.34.4 y `phi4-mini:latest` con digest `78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753`. En preparación, `ollama pull phi4-mini:latest` descarga el modelo si falta. Compara el digest del manifiesto local en `/api/tags` con la configuración. Si se elige otro modelo local, fija su digest en el mismo archivo. Los pesos van fuera de Git.

## Instalación y arranque

Linux, desde la raíz:

```bash
uv sync --locked
cp config/kiosk.example.json runtime/kiosk.json
uv run --locked --offline python -m deploy.run_kiosk --config runtime/kiosk.json
curl -fsS http://127.0.0.1:8765/api/health
```

La configuración de ejemplo permite iniciar la interfaz y comprobar el estado. Si aún falta evidencia revisada, el backend no entrega respuestas institucionales. Para operar con evidencia, aplica el [procedimiento humano](../architecture/m1-corpus-review.md), conserva la revisión con el corpus y reconstruye antes de iniciar el backend:

```bash
uv run --locked --offline python scripts/check_m1_artifacts.py --require-reviewed
uv run --locked --offline python -m ingestion.index
```

Abre `http://127.0.0.1:8765` y comprueba la salud. El supervisor reinicia el backend hasta tres veces ante salidas consecutivas. Si ejecutas Ollama con el supervisor, agrega `--start-ollama` con el puerto 11434 libre y el modelo ya instalado. El supervisor fija `OLLAMA_HOST=127.0.0.1:11434` y `OLLAMA_NO_CLOUD=1`. Si Ollama se administra por separado, configura esos valores en su propio servicio y comprueba su log de inicio. Los comandos de atención no descargan recursos. Detén el supervisor con Ctrl+C.

En Windows, crea `runtime/kiosk.json` con `Copy-Item config/kiosk.example.json runtime/kiosk.json` y usa el mismo comando de uv. Valida primero el flujo manual en el equipo objetivo. La adopción del acceso asignado de Windows 11 Pro con Edge y el arranque tras reinicio requieren una prueba en sitio. [Guía oficial de acceso asignado](https://learn.microsoft.com/windows/configuration/assigned-access/).

## Demostración local del corpus

Para probar la conversación con las fuentes públicas preparadas mientras se realiza la revisión humana, copia la configuración con voz y avatar habilitados a `runtime/kiosk-preview.json` y elige un puerto distinto de 8765, por ejemplo 8766. Arranca el proceso únicamente en el perfil de demostración:

```bash
uv run --locked --offline python -m apps.backend.server --config runtime/kiosk-preview.json --preview-corpus
```

El perfil valida los documentos, el catálogo y las decisiones registradas. Prepara un índice temporal en memoria con los documentos públicos que no tengan un rechazo registrado. Muestra un aviso visible y anuncia por voz que se trata de una demostración. La configuración normal sigue usando el índice aprobado y su registro de revisión. La presentación permite probar audio y movimiento del avatar en ambos perfiles. El visitante puede desactivar la lectura automática de respuestas.

## Voz y avatar opcionales

- Voz de salida: prepara Piper y Daniela con los comandos de abajo. Para el respaldo, instala eSpeak NG 1.52.0 y establece `"tts_command": "espeak-ng"` (o su ruta de instalación) y `"tts_voice": "es-419"`.
- Micrófono: prepara [whisper.cpp v1.9.5](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.5) y su modelo multilingüe fuera de Git. Inicia `whisper-server --host 127.0.0.1 --port 8080 --threads 4 --language es --no-timestamps --model RUTA_MODELO` y establece `"stt_url": "http://127.0.0.1:8080"`. El servidor recibe WAV PCM en memoria sin la opción `--convert`. Consulta el [ensayo de voz](../research/m6-voice.md) para los artefactos probados. Permite micrófono para el origen local del kiosco. Pulsa Hablar y luego Terminar grabación. Revisa la transcripción antes de consultar.
- Avatar: instala el reproductor con `npm ci --prefix assets/avatars --omit=optional --ignore-scripts --no-audit --no-fund` durante preparación. Obtén [Sena v0.5.1](https://github.com/livliv-dev/player/releases/download/v0.5.1/k01.livliv), comprueba el SHA-256 de [atribuciones](../../assets/avatars/README.md), deja el paquete en `runtime/avatars/k01.livliv` y establece `"avatar_file": "runtime/avatars/k01.livliv"`. Reinicia. Al fallar WebGL o el recurso, la interfaz conserva texto y voz disponibles.

### Piper y Daniela

Preparación con conexión desde la raíz. El motor y sus dependencias se fijan en un lockfile separado.

```bash
uv sync --project tools/neural-voice --locked
mkdir -p runtime/voices
voice_revision=e9c8a39444359388adaa94255becb37a5a2b8e51
voice_url="https://huggingface.co/rhasspy/piper-voices/resolve/$voice_revision/es/es_AR/daniela/high"
curl -fL "$voice_url/es_AR-daniela-high.onnx" -o runtime/voices/es_AR-daniela-high.onnx
curl -fL "$voice_url/es_AR-daniela-high.onnx.json" -o runtime/voices/es_AR-daniela-high.onnx.json
```

Configura `piper_python` con `tools/neural-voice/.venv/bin/python` en Linux o `tools/neural-voice/.venv/Scripts/python.exe` en Windows y `piper_model` con `runtime/voices/es_AR-daniela-high.onnx`. El arranque y la síntesis usan los archivos locales. Consulta hashes, atribuciones y resultados en el [ensayo de voz](../research/m6-voice.md#voz-neuronal-daniela).

### Galería y selector de voz

Desde la raíz y con la configuración local ya creada en `runtime/kiosk-preview.json`:

```bash
uv sync --project tools/neural-voice --locked
npm ci --prefix assets/avatars --omit=optional --ignore-scripts --no-audit --no-fund
uv run --locked --offline python scripts/prepare_presentation.py --config runtime/kiosk-preview.json
```

La preparación obtiene los ocho paquetes LivLiv 0.5.1 y tres modelos Piper de una revisión fija. Verifica SHA-256 antes de actualizar la configuración y reutiliza los archivos locales con hash correcto. Reiniciar el proceso para cargar la galería. El backend sirve las miniaturas extraídas de cada paquete. Las fuentes y condiciones se mantienen en [atribuciones de LivLiv](../../assets/avatars/README.md) y en el [ensayo de voces](../research/m6-voice.md#catálogo-de-voces).

Abre **Personalizar asistente** para cambiar de avatar desde la cuadrícula y seleccionar una voz. **Probar voz** reproduce la misma frase con la opción elegida, que también se aplica a las respuestas. En **Más ajustes** quedan el volumen, el encuadre y la importación de archivos `.livliv` de hasta 25 MB. **Nueva consulta** conserva los ajustes. Al terminar la sesión o expirar por inactividad, el navegador vuelve al personaje y la voz iniciales y descarta el personaje importado. Para ofrecer alternativas manuales, usa `avatar_choices` con los campos `name`, `file` y `attribution`. Usa `voice_choices` con `name`, `model` y `speaker` opcional para un modelo con varios hablantes.

Durante la reproducción, **Detener** corta el audio y **Escuchar respuesta** permite volver a leer la misma respuesta con la voz elegida.

La ubicación que ofrece la interfaz corresponde a la dirección general publicada por el SIC. La ubicación exacta del kiosco requiere constatación en sitio. Abrir un mapa externo requiere acción del visitante y conexión.

## Datos, diagnóstico y reversión

Consultas, respuestas, transcripciones, WAV y referencias temporales viven en memoria de la sesión. Cerrar, reemplazar o expirar una sesión descarta su historial y bloquea el trabajo previo. El backend no escribe conversaciones ni audio, y el acceso HTTP se ejecuta sin access log. Inicia los motores en modo local, sin registros detallados de contenido, conversión a archivos ni opciones de depuración de audio.

Si falta evidencia, comprueba el corpus, digest y archivo de índice. Si falla Ollama, comprueba el proceso, nombre del modelo y digest. La salud de voz y avatar señala disponibilidad para ensayos y la interfaz sigue operando por texto ante fallos. Los recursos y las fuentes se actualizan en mantenimiento, fuera de la atención.

Para revertir, detén los procesos, recupera un checkout y configuración de la versión aprobada anterior sin editar la versión activa y reconstruye su índice local. Ejecuta comprobaciones de artefactos, arranque y una consulta de prueba antes del uso público. Los cambios en el índice requieren reiniciar el backend. Los pesos y paquetes se conservan por versión fuera de Git.
