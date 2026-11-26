# Preparación, arranque y reversión local

Instala CPython 3.14.9 y uv 0.13.6. El lockfile fija las dependencias del backend. El entorno observado tiene Ollama 0.34.4 y `phi4-mini:latest` con digest `78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753`. En preparación, `ollama pull phi4-mini:latest` descarga el modelo si falta. Compara el digest del manifiesto local en `/api/tags` con la configuración. Si se elige otro modelo local, fija su digest en el mismo archivo. Los pesos van fuera de Git.

## Instalación y arranque

El [README](../../README.md#arranque-diario) contiene el comando diario. El supervisor inicia o reutiliza Ollama, precarga el modelo de respuesta y arranca el trabajador cuando hay un catálogo PDF configurado. Usa primero `--config RUTA`, después `runtime/kiosk.json` si existe. En ausencia de ambos, toma solo voz y avatar de `runtime/kiosk-preview.json` y conserva el puerto operativo 8765. Detén los procesos que inició el supervisor con **Ctrl+C**.

En Windows, valida primero el flujo manual en el equipo objetivo. La adopción de acceso asignado con Edge y el arranque tras reinicio requieren una prueba en sitio. [Guía oficial](https://learn.microsoft.com/windows/configuration/assigned-access/).

## Demostración del corpus JSON de M1

Para probar la conversación con las fuentes JSON de M1 mientras se realiza su revisión humana, usa una configuración de presentación en `runtime/kiosk-preview.json`. Quita la propiedad `pdf_rag_root` o establece su valor en `null` y elige un puerto distinto de 8765, por ejemplo 8766. Arranca ese perfil con:

```bash
uv run --locked --offline python -m apps.backend.server --config runtime/kiosk-preview.json --preview-corpus
```

El perfil valida los documentos, el catálogo y las decisiones registradas. Prepara un índice temporal en memoria con los documentos públicos que no tengan un rechazo registrado. Muestra un aviso visible y anuncia por voz que se trata de una demostración. El [arranque diario](../../README.md#arranque-diario) usa el catálogo PDF operativo con su propio flujo de publicación. La presentación permite probar audio y movimiento del avatar en ambos perfiles. El visitante puede desactivar la lectura automática de respuestas.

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

`voice_choices` admite hasta 32 alternativas además de la voz principal. Cada entrada referencia un modelo Piper local y, si corresponde, su identificador de hablante. Mantener el `.onnx` y su `.onnx.json` juntos, conservar la procedencia y las condiciones de cada modelo y comprobar una síntesis real antes de habilitarlo. Los pesos se preparan con conexión; la síntesis se ejecuta localmente. Reiniciar el servidor después de actualizar el catálogo.

Para preparar por primera vez la presentación operativa, copia `config/kiosk.example.json` a `runtime/kiosk.json` si todavía no tienes un archivo de configuración propio. Desde la raíz:

```bash
uv sync --project tools/neural-voice --locked
npm ci --prefix assets/avatars --omit=optional --ignore-scripts --no-audit --no-fund
uv run --locked --offline python scripts/prepare_presentation.py --config runtime/kiosk.json
```

La preparación obtiene los ocho paquetes LivLiv 0.5.1 y tres modelos Piper de una revisión fija. Verifica SHA-256 antes de actualizar la configuración y reutiliza los archivos locales con hash correcto. Reiniciar el proceso para cargar la galería. El backend sirve las miniaturas extraídas de cada paquete. Las fuentes y condiciones se mantienen en [atribuciones de LivLiv](../../assets/avatars/README.md) y en el [ensayo de voces](../research/m6-voice.md#catálogo-de-voces).

Abre **Personalizar asistente** para cambiar de avatar desde la cuadrícula y seleccionar una voz. **Probar voz** reproduce la misma frase con la opción elegida, que también se aplica a las respuestas. En **Más ajustes** quedan el volumen, el encuadre y la importación de archivos `.livliv` de hasta 25 MB. **Nueva consulta** conserva los ajustes. Al terminar la sesión o expirar por inactividad, el navegador vuelve al personaje y la voz iniciales y descarta el personaje importado. Para ofrecer alternativas manuales, usa `avatar_choices` con los campos `name`, `file` y `attribution`. Usa `voice_choices` con `name`, `model` y `speaker` opcional para un modelo con varios hablantes.

La galería admite hasta 24 alternativas en `avatar_choices`, además del personaje principal. Para incorporar paquetes propios de forma persistente, conservar los originales, copiar los `.livliv` a `runtime/avatars/` y registrar cada uno en las configuraciones locales que se usen. Conservar los metadatos, condiciones y marca del paquete; los nombres del catálogo no cambian la autoría ni la licencia. Reiniciar el servidor y recargar el navegador para ver el catálogo actualizado.

Para asignar una voz a un personaje, añadir `avatar_voices` al JSON local, por ejemplo `"avatar_voices": {"mi-personaje": "mi-voz"}`. Las claves son identificadores de `avatar_choices` y los valores son identificadores de `voice_choices`; `default` representa el personaje o la voz principal. La configuración rechaza referencias inexistentes. Al cargar correctamente un personaje se selecciona su voz asignada si está disponible; después se puede elegir otra voz manualmente. Los personajes sin asociación conservan la voz seleccionada. **Nueva consulta** conserva la elección y terminar o expirar la sesión restaura la presentación inicial.

`featured_avatar_ids` permite limitar los personajes visibles al iniciar, sin eliminar paquetes ni entradas del catálogo. El primer identificador de la lista define el personaje inicial. Un doble clic sobre **En espera** muestra todo el catálogo durante esa sesión, conservando el aspecto del indicador y sin animaciones nuevas. Un clic simple o un doble clic durante otra actividad no lo despliega. **Nueva consulta** conserva el catálogo desplegado; terminar la sesión, la inactividad o recargar vuelven a la lista inicial. Con `null` se muestran todos los personajes desde el principio.

#### Perfil de personajes y voces del 2026-11-23

[characters-voices.windows.example.json](../../config/characters-voices.windows.example.json) conserva el catálogo de 17 personajes y 21 opciones de voz de la instalación Windows, con estas asociaciones:

| Personaje visible al iniciar | Voz local |
| --- | --- |
| Jaguar chibi | Gevy · México |
| Jaguar UPV | Sharvard · España · masculina (hablante 0) |
| Mika Turing | Cortana · México |
| Panterita | Sharvard · España · femenina (hablante 1) |

La selección del 2026-11-26 conserva el chibi como personaje inicial y añade Jaguar UPV a los visibles. Las voces se sintetizan con Piper, sin modificar el tono. Ambos hablantes Sharvard comparten el mismo modelo; estas cuatro asociaciones requieren tres modelos distintos.

El ejemplo usa las opciones de Ollama del ejemplo general; conserva tu configuración del modelo y del catálogo PDF al trasladar únicamente los campos de presentación. En Linux cambia `piper_python` a `tools/neural-voice/.venv/bin/python`. No sobrescribas una configuración local sin guardar una copia.

Desde el 2026-11-25 los nueve personajes propios y los 20 modelos Piper se incluyen en [assets/presentation/](../../assets/presentation/README.md), con binarios mediante Git LFS. Instala Git LFS y ejecuta `git lfs pull --include="assets/presentation/**"` en esta rama antes de usar el perfil. El [inventario de voces](../../config/piperhub-voices.json) conserva las URLs de origen con revisión fija, destinos y SHA-256; `license_catalog` es solo la etiqueta publicada por PiperHub. Los metadatos de los personajes y los avisos de voces disponibles se conservan junto a los archivos.

Para reconstruir la presentación completa, prepara el reproductor, Piper y los ocho paquetes de muestra con los comandos anteriores, usando una configuración nueva. Estos ocho personajes se descargan del origen oficial y no se redistribuyen en este repositorio. Después aplica los campos de presentación del ejemplo y reinicia el servidor. Los nueve personajes propios y todas las voces se leen directamente de `assets/presentation/`; las instalaciones que ya usan copias en `runtime/` pueden conservar sus rutas locales.

`prepare_presentation.py` instala el catálogo base y reemplaza sus selecciones: ejecútalo antes de aplicar el perfil personalizado. Las condiciones de cada exportación LivLiv y de cada voz se revisan por separado; esta configuración no concede derechos de redistribución o uso institucional. Consulta la [validación local](../../evaluation/reports/local-piperhub-voices-2026-11-23.md) para resultados y límites.

Durante la reproducción, **Detener** corta el audio y **Escuchar respuesta** permite volver a leer la misma respuesta con la voz elegida.

La ubicación que ofrece la interfaz corresponde a la dirección general publicada por el SIC. La ubicación exacta del kiosco requiere constatación en sitio. Abrir un mapa externo requiere acción del visitante y conexión.

## Datos, diagnóstico y reversión

Consultas, respuestas, transcripciones, WAV y referencias temporales viven en memoria de la sesión. Cerrar, reemplazar o expirar una sesión descarta su historial y bloquea el trabajo previo. El backend no escribe conversaciones ni audio, y el acceso HTTP se ejecuta sin access log. Inicia los motores en modo local, sin registros detallados de contenido, conversión a archivos ni opciones de depuración de audio.

Si falta evidencia, consulta el [diagnóstico del catálogo PDF](local-pdf-rag.md#3-verificar-el-catálogo-operativo). Si falla Ollama, comprueba proceso, nombre del modelo y digest. `/api/health` informa la disponibilidad de voz, micrófono y avatar. La interfaz conserva la consulta por texto ante fallos de presentación.

Para revertir la aplicación, detén los procesos y arranca con el checkout, configuración y copia de catálogo de la versión anterior. Verifica el arranque, los recursos y una consulta con cita. Conserva versiones de los pesos y paquetes fuera de Git.
