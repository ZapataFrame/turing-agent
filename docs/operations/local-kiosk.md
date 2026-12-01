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

El perfil valida los documentos, el catálogo y las decisiones registradas. Prepara un índice temporal en memoria con los documentos públicos que no tengan un rechazo registrado. Muestra un aviso visible y anuncia por voz que se trata de una demostración. El [arranque diario](../../README.md#arranque-diario) usa el catálogo PDF operativo con su propio flujo de publicación. La presentación permite probar audio y movimiento del avatar en ambos perfiles. Las respuestas se leen automáticamente cuando hay voz disponible; el visitante puede detener la reproducción.

## Voz y avatar opcionales

- Voz de salida: prepara Piper y Daniela con los comandos de abajo. Para el respaldo, instala eSpeak NG 1.52.0 y establece `"tts_command": "espeak-ng"` (o su ruta de instalación) y `"tts_voice": "es-419"`.
- Avatar: instala el reproductor con `npm ci --prefix assets/avatars --omit=optional --ignore-scripts --no-audit --no-fund` durante preparación y recupera los [nueve personajes propios mediante Git LFS](../../assets/presentation/README.md). El principal usa `"avatar_file": "assets/presentation/avatars/jaguar-chibi.livliv"` y `"avatar_name": "Jaguar chibi"`. Reinicia. Al fallar WebGL o el recurso, la interfaz conserva texto y voz disponibles.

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

### Kokoro ONNX (voces por personaje)

Alternativa neuronal local en CPU documentada en la [decisión 0020](../decisions/0020-kokoro-onnx-local-tts.md), con respaldo automático a Piper y eSpeak NG si falta algún archivo o falla la síntesis. Preparación con conexión desde la raíz:

```bash
uv sync --project tools/kokoro-voice --locked
mkdir -p runtime/voices/kokoro
kokoro_url="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
curl -fL "$kokoro_url/kokoro-v1.0.onnx" -o runtime/voices/kokoro/kokoro-v1.0.onnx
curl -fL "$kokoro_url/voices-v1.0.bin" -o runtime/voices/kokoro/voices-v1.0.bin
sha256sum runtime/voices/kokoro/kokoro-v1.0.onnx runtime/voices/kokoro/voices-v1.0.bin
```

Hashes esperados:
- `kokoro-v1.0.onnx`: `7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5`
- `voices-v1.0.bin`: `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`

El ejemplo [kokoro-voices.example.json](../../config/kokoro-voices.example.json) contiene las cuatro asociaciones de personaje y voz en español latino (`es-419`) para Jaguar chibi, Jaguar UPV, Mika Turing y Panterita. En Windows cambia `kokoro_python` a `tools/kokoro-voice/.venv/Scripts/python.exe` (y `piper_python` si conservas el respaldo). El ajuste de tono de Panterita (`pitch: 1.1`) usa `ffmpeg` con filtro `rubberband` en memoria si está disponible en `PATH`; en caso contrario conserva la salida base de Kokoro. La validación en Windows 11 sigue pendiente.

### Galería y selector de voz

Para preparar por primera vez la presentación operativa, copia `config/characters-voices.windows.example.json` a `runtime/kiosk.json` si todavía no tienes un archivo de configuración propio. En Linux cambia `piper_python` a `tools/neural-voice/.venv/bin/python`. Desde la raíz:

```bash
uv sync --project tools/neural-voice --locked
npm ci --prefix assets/avatars --omit=optional --ignore-scripts --no-audit --no-fund
git lfs pull --include="assets/presentation/**"
```

El perfil contiene nueve personajes propios, con Jaguar chibi como principal y ocho alternativas, y 21 opciones de voz. Los archivos se leen de `assets/presentation/`, con nombres como `jaguar-chibi.livliv`, `jaguar-upv.livliv`, `mika-turing.livliv` y `panther-cub.livliv`. Reinicia el proceso para cargar la galería. El backend sirve las miniaturas extraídas de cada paquete. Las fuentes y condiciones se mantienen en [la guía de recursos](../../assets/presentation/README.md) y en el [ensayo de voces](../research/m6-voice.md#catálogo-de-voces).

Abre **Personalizar asistente** para elegir un personaje en una ventana modal. Puedes cerrarla con el botón de cierre o Escape; el foco regresa al botón de apertura. El visitante no puede cambiar voces, volumen, encuadre ni importar archivos. **Nueva consulta** conserva el personaje; terminar o expirar la sesión restaura el inicial. El operador configura los personajes mediante `avatar_choices` (`name`, `file`, `attribution`) y las voces mediante `voice_choices` (`name`, `model`, `speaker` opcional).

El campo `avatar_voices` del JSON local asocia identificadores de personajes con identificadores de voces; por ejemplo, `{"default": "default", "mika": "cortana"}`. Ambos identificadores deben existir en los catálogos correspondientes; `default` representa el personaje o voz principal. Al cargar correctamente un personaje se selecciona su voz si está disponible. La voz no se elige desde la interfaz: un personaje sin asociación usa la voz principal. Al terminar o expirar la sesión se restaura también la voz asignada al personaje principal.

Las variables de `.env` prevalecen sobre los campos del JSON cuando no se usa `--config`. En particular, `UPV_VOICE_NAME` puede ocultar el nombre de una voz guardada. Conserva copias de los perfiles propios antes de cambiarlos. El [ajuste local del 2026-11-26](../../evaluation/reports/character-voice-repair-2026-11-26.md) documenta la recuperación de las cuatro asociaciones personalizadas, incluida la cuarta del commit `acac5cd`.

La galería admite hasta 24 alternativas y hasta 32 voces.

`featured_avatar_ids` permite limitar los personajes visibles al iniciar, sin eliminar paquetes ni entradas del catálogo. El primer identificador de la lista define el personaje inicial. Un doble clic sobre **Listo** muestra todo el catálogo durante esa sesión, conservando el aspecto del indicador y sin animaciones nuevas. Un clic simple o un doble clic durante otra actividad no lo despliega. **Nueva consulta** conserva el catálogo desplegado; terminar la sesión, la inactividad o recargar vuelven a la lista inicial. Con `null` se muestran todos los personajes desde el principio.

#### Perfil de personajes y voces del 2026-11-23

[characters-voices.windows.example.json](../../config/characters-voices.windows.example.json) conserva un catálogo de nueve personajes propios y 21 opciones de voz, con estas asociaciones:

| Personaje visible al iniciar | Voz local |
| --- | --- |
| Jaguar chibi | Gevy · México |
| Jaguar UPV | Sharvard · España · masculina (hablante 0) |
| Mika Turing | Cortana · México |
| Panterita | Sharvard · España · femenina (hablante 1) |

Jaguar chibi es el personaje principal (`default`) y no se repite entre las ocho alternativas. Los visibles al iniciar son Jaguar chibi, Jaguar UPV, Mika Turing y Panterita. Las alternativas conservan sus identificadores `custom-…`, aunque los archivos tengan nombres legibles. Las voces se sintetizan con Piper, sin modificar el tono. Ambos hablantes Sharvard comparten el mismo modelo; estas cuatro asociaciones requieren tres modelos distintos.

El ejemplo usa las opciones de Ollama del ejemplo general; conserva tu configuración del modelo y del catálogo PDF al trasladar únicamente los campos de presentación. En Linux cambia `piper_python` a `tools/neural-voice/.venv/bin/python`. No sobrescribas una configuración local sin guardar una copia.

Desde el 2026-11-25 los nueve personajes propios y los 20 modelos Piper se incluyen en [assets/presentation/](../../assets/presentation/README.md), con binarios mediante Git LFS. Instala Git LFS y ejecuta `git lfs pull --include="assets/presentation/**"` en esta rama antes de usar el perfil. El [inventario de voces](../../config/piperhub-voices.json) conserva las URLs de origen con revisión fija, destinos y SHA-256; `license_catalog` es solo la etiqueta publicada por PiperHub. Los metadatos de los personajes y los avisos de voces disponibles se conservan junto a los archivos.

Para reconstruir la presentación completa, prepara el reproductor, Piper y los binarios Git LFS con los comandos anteriores. Después aplica los campos de presentación del ejemplo y reinicia el servidor. Los nueve personajes propios y todas las voces se leen directamente de `assets/presentation/`; no hace falta conservar los ocho paquetes de muestra en `runtime/avatars/`.

#### Muestras opcionales de LivLiv

`prepare_presentation.py` permite descargar expresamente los ocho personajes de muestra LivLiv 0.5.1 y tres modelos Piper de una revisión fija. Verifica SHA-256 y reutiliza los archivos locales con hash correcto. Este preparador no se ejecuta durante el arranque diario y reemplaza el catálogo y las voces del perfil indicado; úsalo solo con un archivo separado:

```bash
cp config/kiosk.example.json runtime/kiosk-samples.json
uv run --locked --offline python scripts/prepare_presentation.py --config runtime/kiosk-samples.json
```

Estos ocho personajes se descargan del origen oficial y no se redistribuyen en este repositorio. No se activan al iniciar el perfil propio. Las condiciones de cada exportación LivLiv y de cada voz se revisan por separado; esta configuración no concede derechos de redistribución o uso institucional. Consulta la [validación local](../../evaluation/reports/local-piperhub-voices-2026-11-23.md) para resultados y límites.

Durante la reproducción, **Detener** corta el audio y el icono circular de audio (**Escuchar respuesta** para lectores de pantalla) permite volver a leer la misma respuesta con la voz asignada al personaje.

La ubicación que ofrece la interfaz corresponde a la dirección general publicada por el SIC. La ubicación exacta del kiosco requiere constatación en sitio. Abrir un mapa externo requiere acción del visitante y conexión.

## Datos, diagnóstico y reversión

Consultas, respuestas, transcripciones, WAV y referencias temporales viven en memoria de la sesión. Cerrar, reemplazar o expirar una sesión descarta su historial y bloquea el trabajo previo. El backend no escribe conversaciones ni audio, y el acceso HTTP se ejecuta sin access log. Inicia los motores en modo local, sin registros detallados de contenido, conversión a archivos ni opciones de depuración de audio.

Si falta evidencia, consulta el [diagnóstico del catálogo PDF](local-pdf-rag.md#3-verificar-el-catálogo-operativo). Si falla Ollama, comprueba proceso, nombre del modelo y digest. `/api/health` informa la disponibilidad de voz, micrófono y avatar. La interfaz conserva la consulta por texto ante fallos de presentación.

Para revertir la aplicación, detén los procesos y arranca con el checkout, configuración y copia de catálogo de la versión anterior. Verifica el arranque, los recursos y una consulta con cita. Conserva versiones de los pesos y paquetes fuera de Git.

### Presentación de la conversación

La pantalla de conversación usa fondo morado UPV, escenario para el personaje y panel claro con el historial de preguntas, respuestas y fuentes de la sesión. Cada consulta añade un turno y conserva los anteriores en memoria del navegador. Nueva consulta, terminar sesión, caducidad y recarga descartan ese historial; no se usa almacenamiento local ni base de datos para conservarlo. Solo la respuesta más reciente conserva el control de lectura, porque el backend vincula la síntesis a la solicitud vigente. En pantallas estrechas la consulta aparece primero y el enlace «Ver asistente» permite llegar al personaje. El modal contiene únicamente la selección de personajes y el cierre. Las atribuciones y voces se conservan en la configuración y documentación del operador; no se muestran bajo el avatar. El panel conserva el campo de escritura al pie y desplaza las respuestas y preguntas sugeridas dentro de su área de lectura. No hay barra superior ni enlace administrativo en el asistente: la administración se abre directamente en `/admin/` y conserva su autenticación.

Al elegir otro personaje se inicia una conversación limpia: se vacían los turnos visibles y se envía `new_query` al backend, que cierra la sesión anterior, borra su contexto y crea otra sesión con un identificador y época nuevos. Después aparece la presentación y se reproduce con la voz asociada. El botón **Detener** permite interrumpirla. La selección del personaje es el gesto que habilita audio en el navegador; la carga inicial no inicia una presentación automática. Si falla el audio, el texto permanece visible. `/api/health` publica `introduction_text`, la misma definición usada por `/api/voice/intro`, para mantener texto y voz coincidentes.

Para aplicar estos cambios, reinicia el backend y recarga el navegador con Ctrl+Shift+R. El recorrido `KIOSK_CHROMIUM=/ruta/a/chromium node tests/e2e/kiosk.mjs` comprueba escritorio y móvil con motores simulados; no sustituye la prueba de audio y legibilidad en el equipo de instalación.

Las referencias de cada respuesta quedan bajo **Ver fuentes**, cerrado inicialmente. La línea breve de ayuda enlaza al teléfono general (834) 171 1100; no promete soporte especializado de SIISU ni un horario. Procedencia: [ficha pública del SIC](https://sic.gob.mx/ficha.php?disciplina=&table=universidad&table_id=3497), consultada nuevamente en su página pública el 2026-11-26; coincide con la captura y el registro de contacto del 2026-11-20. La [ficha estatal de transparencia](https://transparencia.tamaulipas.gob.mx/informacion-publica/entidades/universidad-politecnica-de-victoria/) publica la misma línea con una extensión propia de transparencia, que no se ofrece como ayuda general. No se comprobó atención telefónica efectiva.

El compositor usa un solo botón: **Consultar** en reposo y **Detener** durante recuperación o reproducción. Cancelar devuelve el botón a su estado de consulta. Los estados y avisos se agrupan en una pila compacta arriba a la derecha del personaje, sin ocupar filas del panel de conversación. En móvil la pila se fija en la esquina superior derecha para seguir visible aunque el personaje esté más abajo. Los errores y avisos de recuperación permanecen accesibles.

### Personalidad de los cuatro personajes

La presentación reconoce los nombres configurados (sin distinguir mayúsculas):

| Personaje | Estilo | Inicio de una respuesta respaldada |
| --- | --- | --- |
| Jaguar chibi | Juguetón y cercano | «¡Vamos a verlo!» |
| Jaguar UPV | Alfa imponente de 40 años, millonario, brillante y carismático; ejecutivo serio, enfocado y dominante | Tras el dato: «Bien, gatita. Aquí llevo el mando: cabeza fría, datos claros y cero rodeos. ¿Qué revisamos ahora?» |
| Mika Turing | Himedere elegante, consentida y orgullosa; realeza cómica con un lado tierno | «Solo porque eres tú, te concedo este favor real. Veamos lo que dicen las fuentes.» |
| Panterita | Neko juguetona, segura, bromista y algo presumida; traviesa y atenta | Tras el dato: «¿Ves? Para eso tienes a una felina atenta a los detalles, nya~.» |

Jaguar UPV interpreta una identidad ficticia de 40 años, millonario y en la cima de su carrera, con iPhone,
MacBook, Apple Watch e iPad sincronizados. Usa «gatita» y «chiquita», humor de autoridad exagerada
y toma la iniciativa al orientar. Estos rasgos pertenecen al personaje; no son
hechos de la universidad ni documentos del corpus. Su tono dominante no cambia
la obligación de verificar datos ni la disponibilidad de los controles de sesión.

Cada uno tiene un saludo propio, compartido entre texto y síntesis. Para asignar
un estilo a otro nombre, el operador puede añadir `avatar_personalities` al JSON,
por ejemplo `{"default": "playful", "mika": "curious"}`. Los perfiles permitidos
son `playful`, `confident`, `curious` y `gentle`; las claves deben existir en la
galería. El arranque conserva este campo al tomar el perfil de presentación.
Un personaje sin coincidencia ni asignación usa el estilo general.

La petición de consulta y la presentación de voz admiten `avatar_id` opcional,
validado contra la galería configurada; omitirlo selecciona el principal. El
backend añade frases de acompañamiento controladas después de verificar la evidencia,
sin reescribirla ni cambiar citas, vigencia, abstención o parámetros de Ollama.
Es una primera diferenciación de presentación; no incorpora generación libre de
personajes ni cambios de entonación, gestos o velocidad de Piper. Si una respuesta
ya ocupa el límite de 8,000 caracteres, conserva el texto completo sin añadir la
frase larga. Panterita conserva además su «nya~» en una línea separada; el contrato
de respuesta admite los seis caracteres adicionales, hasta 8,006. Cambiar personaje sigue iniciando una conversación limpia.

La consulta del visitante se introduce por texto. Por aclaración del usuario del
2026-11-26 no se contempla la opción **Hablar**: el kiosco no muestra un control
de micrófono, no solicita su permiso y no carga captura ni transcripción en el
navegador. La presentación invita a escribir. Se conservan la voz de salida,
**Detener** y **Escuchar respuesta**. La integración STT previa del backend queda
como antecedente técnico, sin acceso desde la interfaz ni requisito de operación.
Véase la [decisión de alcance](../decisions/0014-text-input-spoken-output.md).

Panterita prioriza la respuesta respaldada y añade después una frase breve de
orgullo felino. Ante falta de evidencia conserva la advertencia sin bromas sobre
la dificultad del visitante. Los saludos, agradecimientos y elogios completos
tienen respuestas sociales propias, sin citas ni llamada al modelo. Un mensaje
que combina agradecimiento y una pregunta concreta sigue el recorrido de evidencia.
Por nueva indicación del usuario, «nya~» aparece en cada texto de Panterita:
presentación, saludo, agradecimiento, respuesta respaldada y aviso de falta de
evidencia, aclaración o conflicto. Ya no se limita según los turnos anteriores. No se añaden acciones entre asteriscos, para mantener
natural la síntesis, ni comentarios automáticos durante la inactividad. Esta sigue
cerrando la sesión según el tiempo configurado. El identificador de configuración
`gentle` se conserva para no invalidar las asociaciones existentes de Panterita.

Mika Turing trata al visitante como su «súbdito favorito» y presenta su ayuda como
un favor real. La arrogancia es cómica y no impide orientar ni altera la evidencia.
Tiene respuestas sociales propias para saludos, agradecimientos y elogios completos;
«Fufufu~» aparece solo al recibir reconocimiento y se omite si ya está en cualquiera
de los dos turnos anteriores. Ante expresiones reconocidas de frustración, cansancio
o tristeza, cambia el orgullo por un mensaje de ánimo y pide precisar el problema.
Si ese mensaje incluye una pregunta concreta, conserva la consulta al corpus y sus
citas, con una frase de acompañamiento amable. Este reconocimiento usa expresiones
acotadas; no constituye detección general de emociones. No incluye gestos ni
berrinches automáticos por inactividad. El perfil conserva el identificador
`curious` para mantener compatibles las asociaciones existentes.

Jaguar UPV alterna «gatita» y «chiquita» a partir del último apelativo de las
respuestas de la sesión; repetir una petición conserva el resultado idempotente.
Los mensajes sociales completos como «¿Qué haces?», «Gracias» o «No entiendo esto»
reciben respuestas propias, con anécdotas ficticias del ejecutivo y preguntas para
continuar la plática. Una consulta que mezcla agradecimiento o charla con datos
universitarios pasa por la recuperación habitual. En respuestas respaldadas,
el dato y su advertencia de vigencia aparecen primero; después, el tono dominante
y la invitación a continuar. Ante falta de evidencia no promete resolver sin
fuentes. La ficción de negocios, riqueza y dispositivos nunca entra al corpus
ni produce citas institucionales. No cambia los controles del visitante.

### Envío, lectura e inactividad

Desde el 28 de noviembre de 2026, el campo de escritura se vacía al enviar una consulta aceptada por la sesión, mientras el mensaje permanece en su burbuja. Al mostrar una respuesta se desplaza el panel de conversación hasta su inicio, sin mover el foco a otro control ni desplazar toda la página; la animación respeta la preferencia de reducir movimiento. La inactividad predeterminada es de 300 segundos (cinco minutos), configurable con `UPV_KIOSK_IDLE_TIMEOUT_SECONDS` o `idle_timeout_seconds`.

El saludo inicial visible usa el mismo `introduction_text` que la presentación hablada del personaje. Al terminar la sesión o vencer la inactividad se actualiza para el personaje restaurado; al iniciar una consulta nueva conserva el del personaje seleccionado. Este cambio de texto no reproduce audio automáticamente ni crea una sesión.

### Presentación y conversación del incremento local

Los saludos, las capacidades y el nombre del personaje responden sin consultar documentos. Las preguntas mixtas conservan la recuperación. Las respuestas factuales usan un plan cerrado de presentación de Ollama; los hechos y citas permanecen íntegros. El plan de estilo puede reutilizarse en memoria sin guardar preguntas ni respuestas. Un fallo del motor no se presenta como prueba de ausencia documental.

Las citas abren el PDF local en su página, conservando la URL de procedencia en el registro. Las miniaturas usan la portada de 768 píxeles y encuadre superior. Al pulsar el personaje sigue el puntero dentro del escenario y vuelve al reposo al salir; se respeta movimiento reducido.

Los nueve paquetes propios del perfil del 2026-11-30 tienen nombres legibles y reconstrucciones visuales registradas en `assets/presentation/avatars/visual-edits.json`. Los ocho modelos de muestra se retiraron de `runtime/avatars/`; el catálogo operativo y las asociaciones de voz se conservan.
