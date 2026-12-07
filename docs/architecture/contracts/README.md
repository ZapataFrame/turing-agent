# Contratos HTTP del kiosco 1.0.0

JSON Schema 2020-12, con identificadores `urn:upv-kiosk:contracts:<name>:1.0.0`. El backend registra los esquemas localmente. Valida las solicitudes y las respuestas de conversación, comprueba la correlación de sesión, solicitud y generación, y comprueba que la fuente siga siendo elegible. Los ejemplos son datos técnicos. [Casos positivos y negativos](examples/contract-cases.json)

| Método y ruta | Entrada y salida |
| --- | --- |
| GET `/api/health` | Identificador del kiosco, disponibilidad, catálogo de voces, personajes y estado de Tavily. |
| POST `/api/sessions` | `session-create` → `session` (201). |
| POST `/api/query-status` | `query-status-request` → `query-status`: fase efímera de esa consulta. No renueva el vencimiento ni devuelve contenido. |
| POST `/api/query` | `query` → `response` o `error`. Devuelve `X-Kiosk-Expires-At`. |
| POST `/api/session-command` | `session-command` → `session`. Detener, nueva consulta o terminar sesión. |
| POST `/api/session-activity` | `session-activity` → 204 con `X-Kiosk-Expires-At`. |
| POST `/api/reset` | Recupera la interfaz tras perder la sesión. Exige origen local exacto y devuelve 204. |
| GET `/api/campus` | Dirección, cita del SIC y enlace externo al mapa. |
| GET `/api/documents/{version_id}/original.pdf` | PDF publicado. Las citas añaden `#page=N`. |
| POST `/api/voice/speak` | `voice`: correlación, `response_request_id`, `request_id` nuevo, `segment_index` desde 0 y `voice_id` opcional. Devuelve WAV y cabeceras `X-Kiosk-Speech-Remaining-Ms`, `X-Kiosk-Speech-Segments`. Sin `response_request_id`, solo admite la última respuesta (legado). |
| POST `/api/voice/intro` | Misma correlación. Sintetiza la presentación del personaje. |
| POST `/api/voice/finish` | Correlación de voz sin `voice_id`. Acusa el fin y devuelve 204. |

Las consultas admiten 1–2000 caracteres y las respuestas hasta 8006 caracteres y ocho citas. Una respuesta factual incluye evidencia. Un conflicto cita documentos distintos. Una abstención o aclaración lleva citas y acciones vacías. La acción de ubicación se asocia a la cita del SIC.

Los identificadores de sesión son opacos. `generation_epoch` evita aceptar comandos o resultados de generaciones obsoletas. La síntesis reserva la sesión hasta el acuse de reproducción o el vencimiento de su reserva. La política del navegador deniega el micrófono. Ejecuta los casos con `uv run --locked --offline python -m unittest tests.unit.test_contracts`. [Verificación de integración](../../../CONTRIBUTING.md#verificacion)

La lectura retenida exige personaje y voz correspondientes al turno original, sesión y generación vigentes, y fuentes elegibles antes y después de sintetizar. Cada parte tiene una operación nueva; `/api/voice/finish` cancela también síntesis pendiente y renueva el vencimiento mediante `X-Kiosk-Expires-At`. No altera los dos turnos de contexto del RAG ni `latest_completed`. El índice audible guarda 32 respuestas completadas, independientemente de intentos fallidos. [Decisión 0022](../../decisions/0022-session-response-playback.md).

Las fases de consulta son `reviewing_query`, `local_search`, `web_search`, `reading_sources`, `composing` y `completed`. La correlación exige sesión/generación vigentes y un identificador conocido; se rechazan texto adicional y campos arbitrarios. La fase web solo procede de la ejecución de Tavily ya habilitado. El estado no dispara inferencia ni consultas externas. [Decisión 0023](../../decisions/0023-query-phases-and-visitor-presence.md).

La sesión incluye `idle_warning_seconds` como ventana del aviso, limitada al plazo total `idle_timeout_seconds`. Es un campo opcional para compatibilidad con respuestas anteriores (30 s si falta). El plazo total predeterminado es 150 s: 120 s antes del aviso y 30 s de cuenta regresiva.

## Captura de voz revisable

`POST /api/voice/capture` valida `capture.schema.json`: correlación de sesión/época/solicitud y acción `reserve`, `start`, `stop` o `cancel`. La reserva excluye otras operaciones y expira a los 50 segundos sin avance.

`POST /api/voice/transcribe` recibe el audio con tipo WebM, Ogg, MP4 o WAV, máximo 2 MiB. `X-Kiosk-Correlation` contiene JSON conforme a `query-status-request.schema.json`. Requiere una captura de esa sesión previamente detenida. Devuelve `transcription.schema.json`: solo correlación y texto revisable, sin enviar consultas al RAG ni conservar el audio. Origen, firmas, tamaño, identidad y estado se validan en el backend; los errores no exponen rutas del motor.
# Categoría de presentación de las respuestas

`POST /api/query` conserva el JSON `1.0.0` y añade la cabecera `X-Kiosk-Response-Kind`: `standard`, `out_of_scope` o `safety`. Sin cabecera se interpreta `standard`. La categoría acompaña al resultado también en reintentos idempotentes y se invalida con la sesión. No es una puntuación clínica ni un dato que deba persistirse. Las respuestas de apoyo y redirección usan `needs_clarification`; pueden carecer de citas y acciones.
