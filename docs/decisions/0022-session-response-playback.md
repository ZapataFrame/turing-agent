# 0022 — Respuestas retenidas y operaciones de lectura

2 de diciembre de 2026. Implementación de UI-05 y dependencia mínima de VOZ-05.

Cada sesión conserva en memoria un índice independiente de hasta 32 respuestas completadas y su personaje. La ventana de idempotencia de consultas sigue limitada a 32 intentos y el contexto del RAG sigue limitado a dos turnos. Los fallos y cancelaciones no expulsan respuestas completadas del índice audible. Nueva consulta, cierre y expiración borran estos conjuntos.

El cliente de voz envía `response_request_id` para seleccionar una respuesta retenida y un `request_id` nuevo para cada fragmento de audio. El servidor recupera el texto y el contexto autorizados: el navegador no envía texto ni rutas para sintetizar. Se conserva el formato legado, restringido a la última respuesta y sin segmentación. No se amplía el contrato de consultas.

El servidor divide el texto sin pérdida en fragmentos de hasta 900 caracteres, favoreciendo límites de palabras. Cada WAV sigue sujeto a los límites de 16 MiB y 180 segundos y a la comprobación de fuentes antes y después de sintetizar. El cliente solicita, reproduce y libera cada parte antes de pedir la siguiente, con un controlador cancelable único. `X-Kiosk-Speech-Segments` comunica el número de partes. No se persisten audio ni conversaciones.

Consulta, lectura y presentación tienen tipos de trabajo separados. Detener voz cancela la síntesis o libera su reserva sin invalidar la respuesta, cambiar la generación ni modificar el contexto. El acuse contiene la identidad de la operación concreta: un acuse antiguo no libera otra lectura del mismo texto. Una fuente retirada durante síntesis libera también la reserva. Una parte que exceda los límites de audio falla de forma explícita; no se reproduce truncada.

Esto no completa optimización de latencia, streaming, caché, normalización general ni validación perceptiva de Kokoro. La aceptación del equipo Windows y de visitantes sigue pendiente.
