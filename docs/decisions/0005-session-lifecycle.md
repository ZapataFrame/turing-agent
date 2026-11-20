# 0005 — Sesión limpia y cancelación con época de generación

Fecha: 2026-11-20. Estado: propuesta técnica para revisión mediante PR; documentación de contrato, no implementación o validación. Cubre decisiones de M1-04 y se desarrolla en [sesión y cancelación](../architecture/m1-session-and-cancellation.md).

## Contexto

El kiosco tiene una sesión activa por instalación y no conserva audio o conversaciones por defecto. Debe permitir nueva consulta, detención y reinicio por inactividad; ningún resultado del visitante anterior puede llegar a una sesión nueva. La elección de frameworks, STT/TTS y detalles de LivLiv todavía requiere evaluación.

Detener la conexión del cliente no garantiza que todos los motores o dispositivos abandonen el trabajo. Además de cancelar hay que decidir qué resultados siguen autorizados para publicarse.

## Alternativas consideradas

| Alternativa | Ventaja | Límite |
| --- | --- | --- |
| Conservar sesión/contexto al pulsar Nueva consulta | Facilita continuar una conversación | Una persona puede heredar contexto ajeno y el nombre del control no comunica ese efecto. |
| Crear sesión limpia al pulsar Nueva consulta | Frontera visible entre visitantes y contexto descartado | La continuación requiere enviar la siguiente pregunta sin usar ese control. |
| Confiar solo en abortar HTTP o matar motores | Mecanismo sencillo cuando una dependencia coopera | No cubre respuestas ya encoladas, callbacks, fallos de red o motores que no cancelen inmediatamente. |
| Cancelación cooperativa más identidad/época | Separa liberación de recursos de permiso para producir efectos | Exige transportar y comprobar identificadores en cada etapa y serializar las operaciones por kiosco. |

## Decisión propuesta

1. `new_query` termina la sesión anterior y crea otra con `session_id` nuevo, sin historial, respuesta ni selección temporal anterior. Enviar otra pregunta desde `ready` continúa la misma sesión sin introducir conversaciones guardadas.
2. `end_session` deja la sesión terminal; la siguiente interacción inicia una sesión nueva. Inactividad termina con estado `expired`, también terminal. Una creación inicial mientras ya exista sesión vigente devuelve conflicto sin restaurar contexto; el reemplazo es explícito.
3. `stop_response` cancela la solicitud activa y vuelve a `ready` en la misma sesión. Conserva únicamente turnos anteriores completos y validados; elimina el turno cancelado del historial que se enviaría al modelo.
4. Relacionar cada trabajo y efecto con `kiosk_id`, `session_id`, `request_id` y `generation_epoch`. El backend incrementa la época al invalidar trabajo o reemplazar/terminar sesión y comprueba la época esperada de cada operación de forma atómica.
5. Cancelar captura, STT, recuperación, LLM, TTS, cola, reproducción y animación según etapas disponibles. La invalidación precede a la limpieza; no esperar a que un motor libere recursos para impedir resultados tardíos.
6. Aplicar el descarte por identidad y época antes de publicar cada salida o acción, incluidos segmentos de audio y eventos del avatar. En el cliente, detener reproducción y bloquear salidas de la solicitud al pulsar cancelar aunque el acuse del backend tarde.
7. Mantener una sola solicitud activa por kiosco. Una consulta diferente durante `processing` se rechaza; no crear una cola implícita. Mientras haya síntesis/audio activos el ciclo de solicitud sigue en `processing`.
8. Usar `request_id` y `command_id` para reintentos: misma identidad y mismo payload no repiten efectos; identidad reutilizada con contenido distinto se rechaza. No reanudar consultas canceladas ni persistir conversaciones para lograr deduplicación.
9. Tratar estados, límites y timeouts como configuración comprobable. Los valores iniciales de 120 segundos de inactividad, 60 de presupuesto global de solicitud, incluyendo TTS/audio cuando existan, y 2 de limpieza cooperativa son propuestas reversibles; no mediciones ni garantías de latencia.

## Consecuencias

El adaptador LivLiv, reproducción de audio y frontend deberán respetar el mismo permiso de publicación que el backend. El fallo del avatar no bloquea controles o texto. La ubicación configurada y el corpus público sobreviven al cierre; los datos de visitante no.

El reinicio del backend no recupera sesiones. La nueva identidad de sesión, junto con la ausencia de una solicitud vigente anterior, protege de callbacks de una instancia previa aunque el contador de época en memoria se reinicie.

La estructura JSON valida identificadores y tipos; no demuestra exclusión mutua, cancelación de audio, fidelidad de citas o limpieza real. Estos comportamientos necesitan implementación y pruebas posteriores de los casos de aceptación descritos. No se introducen paquetes, servicios ni almacenamiento persistente mediante esta decisión.

## Evidencia y revisión pendiente

La investigación del documento de arquitectura contrasta idempotencia HTTP (RFC 9110), cancelación cooperativa (WHATWG DOM) y errores HTTP (RFC 9457). Se usan como fundamentos, no como prueba de una integración ejecutada.

Pendiente: revisión de esta propuesta y esquemas asociados, implementación del backend y adaptadores, elección y medición de límites reales, pruebas de carreras y reinicios, validación en hardware y aceptación humana. La sustitución de estos valores o políticas se registrará como modificación de decisión y no como resultado medido retroactivamente.
