# Contratos HTTP del kiosco 1.0.0

JSON Schema 2020-12, con identificadores `urn:upv-kiosk:contracts:<name>:1.0.0`. El backend registra los esquemas localmente. Valida las solicitudes y las respuestas de conversación, comprueba la correlación de sesión, solicitud y generación, y comprueba que la fuente siga siendo elegible. Los ejemplos son datos técnicos. [Casos positivos y negativos](examples/contract-cases.json)

| Método y ruta | Entrada y salida |
| --- | --- |
| GET `/api/health` | Identificador del kiosco, disponibilidad, catálogo de voces, personajes y estado de Tavily. |
| POST `/api/sessions` | `session-create` → `session` (201). |
| POST `/api/query` | `query` → `response` o `error`. Devuelve `X-Kiosk-Expires-At`. |
| POST `/api/session-command` | `session-command` → `session`. Detener, nueva consulta o terminar sesión. |
| POST `/api/session-activity` | `session-activity` → 204 con `X-Kiosk-Expires-At`. |
| POST `/api/reset` | Recupera la interfaz tras perder la sesión. Exige origen local exacto y devuelve 204. |
| GET `/api/campus` | Dirección, cita del SIC y enlace externo al mapa. |
| GET `/api/documents/{version_id}/original.pdf` | PDF publicado. Las citas añaden `#page=N`. |
| POST `/api/voice/speak` | Correlación de `query` sin `text`, con `voice_id` opcional. Devuelve WAV de la última respuesta y `X-Kiosk-Speech-Remaining-Ms`. |
| POST `/api/voice/intro` | Misma correlación. Sintetiza la presentación del personaje. |
| POST `/api/voice/finish` | Correlación de voz sin `voice_id`. Acusa el fin y devuelve 204. |

Las consultas admiten 1–2000 caracteres y las respuestas hasta 8000 caracteres y ocho citas. Una respuesta factual incluye evidencia. Un conflicto cita documentos distintos. Una abstención o aclaración lleva citas y acciones vacías. La acción de ubicación se asocia a la cita del SIC.

Los identificadores de sesión son opacos. `generation_epoch` evita aceptar comandos o resultados de generaciones obsoletas. La síntesis reserva la sesión hasta el acuse de reproducción o el vencimiento de su reserva. La política del navegador deniega el micrófono. Ejecuta los casos con `uv run --locked --offline python -m unittest tests.unit.test_contracts`. [Verificación de integración](../../../CONTRIBUTING.md#verificacion)
