# M1-04 — Sesión del kiosco y cancelación

Fecha: 2026-11-20. Estado: contrato propuesto para revisión e implementación posterior. No existe todavía un backend que ejecute estas transiciones ni evidencia de cancelación de audio real. Complementa el [contrato de consulta/respuesta](m1-query-response-contract.md), los [esquemas](contracts/README.md), la [decisión 0005](../decisions/0005-session-lifecycle.md) y el [alcance acordado](m1-scope-and-offline.md).

## Problema, fundamentos y responsabilidades

Una persona debe poder detener una respuesta o dejar el kiosco sin que su texto, contexto o audio llegue al siguiente visitante. Interrumpir una petición HTTP no asegura que un motor de inferencia, un sintetizador o un reproductor haya terminado. Se necesitan tanto señales de cancelación como una regla que impida publicar resultados obsoletos.

La sesión agrupa contexto efímero de un visitante; la solicitud identifica una consulta; la generación identifica la versión de trabajo que todavía puede producir efectos. Un identificador no sustituye a los otros. El backend es la autoridad de vigencia y sesión. El frontend y los adaptadores aplican además el mismo descarte para impedir reproducción o cambios visuales tardíos.

| Entrada | Resultado contractual | Límite |
| --- | --- | --- |
| Crear sesión para un kiosco configurado | Sesión nueva en `ready` | No recupera conversaciones previas ni identifica a una persona. |
| Consulta válida de sesión vigente | Una solicitud activa y estado `processing` | Una sola solicitud activa por kiosco; no hay cola implícita de visitantes. |
| Comando de control | Efecto único, nueva época cuando corresponda y estado actualizado | El acuse acredita invalidación contractual; no prueba que un proceso externo haya liberado ya CPU/GPU. |
| Resultado o callback de un adaptador | Se publica solo si sigue vigente | Debe comprobarse antes de cada efecto, no solo al comenzar el trabajo. |

El campo `kiosk_id` identifica una instalación configurada; no es una credencial ni autoriza por sí mismo a gestionar cualquier kiosco. La implementación deberá limitar origen/canal y administración según su configuración, sin exponer servicios de inferencia directamente al frontend.

## Identificadores y barrera de publicación

Los nombres se corresponden con los esquemas propuestos:

- `kiosk_id`: kiosco registrado en la configuración del backend.
- `session_id`: identificador opaco nuevo al crear o reemplazar sesión; no debe reutilizarse al reiniciar el backend.
- `request_id`: identificador de consulta generado por el cliente y único en esa sesión. Un reintento conserva este valor; una consulta diferente usa otro.
- `generation_epoch`: entero positivo asignado por el backend, creciente por kiosco durante su ejecución. Aumenta al cancelar/reemplazar trabajo o terminar sesión. Los comandos y consultas incluyen la época esperada, que se comprueba atómicamente con la aceptación de la operación.
- `command_id`: identificador propio para reintentar un comando sin duplicar sus efectos.

Cada unidad de trabajo y cada callback conserva `(kiosk_id, session_id, request_id, generation_epoch)`. Solo se admite una salida cuando la sesión y época siguen siendo las actuales, la solicitud continúa activa, no está cancelada y se cumplen los permisos/referencias del contenido. Una marca horaria no sustituye estas comprobaciones.

En reinicio de backend no se restaura ninguna sesión de visitante. Aunque el contador en memoria vuelva a comenzar, un `session_id` nuevo y la ausencia de una solicitud activa anterior impiden aceptar eventos de la instancia previa. Los adaptadores deben descartar su trabajo pendiente al reconectar, no asignarle la sesión nueva.

La publicación incluye texto, fragmentos de streaming, síntesis, incorporación a la cola, reproducción de cada segmento, eventos del avatar, ubicación/mapa y apertura de enlaces. Comprobar vigencia una sola vez antes de invocar Ollama es insuficiente.

## Estados y transiciones

`ready` y `processing` pertenecen a una sesión vigente. `ended` y `expired` son terminales y no se reactivan. `active_request_id` solo aparece mientras el estado es `processing`.

```mermaid
stateDiagram-v2
    [*] --> ready: Crear sesión
    ready --> processing: Aceptar consulta
    processing --> ready: Finalizar todos los efectos
    processing --> ready: stop_response / error controlado
    ready --> ended: end_session / reemplazo
    processing --> ended: end_session / reemplazo
    ready --> expired: Inactividad
    processing --> expired: Inactividad
    ended --> [*]
    expired --> [*]
```

`new_query` termina la sesión anterior y crea otra con `session_id` y época nuevos; el `ready` resultante pertenece a esa sesión nueva, no es una transición de reactivación de la anterior. Cerrar la sesión mediante `end_session` no crea otra hasta una interacción posterior de inicio. La creación inicial acepta únicamente kiosco y versión de esquema; sin identificador de operación no promete un acuse idéntico al reintentar. Si ya existe una sesión vigente, devuelve conflicto en vez de crear otra, recuperar su contexto o devolverlo a una instancia recién cargada. La implementación deberá documentar la recuperación de una interfaz que perdió sus identificadores, sin restaurar automáticamente la conversación del visitante previo.

| Estado/origen | Evento | Efecto indivisible en backend | Resultado visible esperado |
| --- | --- | --- | --- |
| Sin sesión vigente | Crear | Asignar sesión nueva, época vigente y estado `ready` | Pantalla limpia; entrada de texto disponible. |
| `ready` o `processing` | Otra creación inicial | Rechazar con `session_conflict`; no sustituir ni devolver conversación | Conservar la sesión actual; usar control explícito de reemplazo o recuperación prevista. |
| `ready` | Consulta válida | Registrar identidad de solicitud y pasar a `processing` | Estado de trabajo; no duplicar envío por doble clic. |
| `processing` | Otra consulta con `request_id` diferente | Rechazar con conflicto; no encolar | Pedir detener o esperar; mantener controles. |
| `processing` | Respuesta/acción válida, sin efectos pendientes | Retirar solicitud activa y pasar a `ready` | Resultado presentado; puede continuar la misma sesión. |
| `processing` | `stop_response` de la solicitud activa | Incrementar época, invalidar solicitud y volver a `ready` | Detener salida; conservar solo turnos previos completos. |
| `ready` o `processing` | `new_query` | Invalidar época, terminar sesión anterior, crear sesión nueva y limpiar | Nueva consulta sin contexto anterior. |
| `ready` o `processing` | `end_session` | Invalidar época, terminar sesión y limpiar | Volver al inicio sin respuesta anterior. |
| `ready` o `processing` | Vencer inactividad | Invalidar época, marcar `expired` y limpiar | Inicio limpio; siguiente visitante crea sesión nueva. |
| Cualquier estado | Callback con sesión/época/solicitud obsoleta | Descartar; no generar efecto ni cambiar sesión | Ningún texto, sonido, mapa o animación tardíos. |
| Terminal | Consulta nueva con la sesión vieja | Rechazar; no recuperar contexto | Informar sesión no vigente y permitir iniciar otra. |

En el primer incremento por texto, terminar todos los efectos significa haber entregado el resultado final o el error controlado. Cuando se integren voz y avatar, `processing` comprende TTS, cola y reproducción activos: no debe cambiar a `ready` por terminar el LLM mientras aún queda audio de la solicitud. Los adaptadores deberán notificar finalización o fallo de sus efectos; un timeout evita que una notificación perdida retenga el kiosco indefinidamente.

## Nueva consulta, continuación y contexto

La propuesta elige **Nueva consulta = sesión limpia** para que un visitante pueda empezar sin arrastrar conversación. Enviar otra pregunta desde `ready` sin pulsar ese control continúa la misma sesión; no se añade un mecanismo de identificación personal ni una función de conversaciones guardadas.

`stop_response` cancela el turno actual y conserva en memoria solo el historial anterior que haya sido validado y finalizado. No incorpora una transcripción parcial, un borrador interrumpido ni una respuesta sin validar al historial del modelo. La interfaz puede conservar una indicación de interrupción para la sesión vigente, pero no presentarla como respuesta completa ni enviarla al visitante siguiente.

Al terminar, expirar o reemplazar sesión se elimina contexto, transcripción, respuesta mostrada, referencias temporales, selección temporal de mapa, mensajes de error que contengan datos de consulta y colas de audio. La ubicación configurada del kiosco y los documentos públicos versionados son datos de instalación/conocimiento; no se borran como si fueran conversación. No conservar audio ni conversaciones en archivos o logs por defecto.

## Orden de cancelación y adaptadores

1. En la interacción local, bloquear nuevos efectos de la solicitud y silenciar/detener su reproducción visible/audible. Esto no espera a que el backend responda.
2. Enviar el comando con `command_id`, identidad de sesión y `generation_epoch` esperada; `stop_response` incluye el `request_id` activo.
3. En el backend, serializar las operaciones del kiosco o usar una comparación y actualización atómicas: comprobar precondiciones, incrementar época e invalidar el trabajo antes de enviar señales de cancelación.
4. Señalar cancelación de captura, STT, recuperación, generación, TTS, cola, audio y avatar según las etapas disponibles. Vaciar segmentos ya preparados para la solicitud cancelada; impedir que se agreguen otros.
5. Confirmar el estado actualizado al cliente. El descarte por identidad/época sigue activo aunque un motor no permita interrumpir inmediatamente su cómputo.
6. Liberar recursos cuando terminen los adaptadores. Si la limpieza falla o vence su plazo, aislar el trabajo viejo y registrar un diagnóstico sin texto/audio del visitante; no volver a asociarlo a una sesión nueva.

El apagado de un socket o una señal `AbortSignal` es una herramienta de cancelación cooperativa, no una prueba de que todo efecto externo se detuvo. Los eventos del avatar se vinculan a la misma solicitud que el audio. No reiniciar toda la lógica RAG porque falle LivLiv; debe quedar disponible la alternativa por texto.

## Expiración y límites configurables propuestos

Valores iniciales propuestos para implementar y ajustar posteriormente; no son mediciones ni objetivos de rendimiento validados:

| Parámetro | Propuesta inicial | Regla |
| --- | --- | --- |
| `idle_timeout_seconds` | 120 | Reinicio por falta de interacción deliberada del visitante. |
| `request_timeout_seconds` | 60 | Presupuesto global desde aceptación hasta fin de sus efectos: incluye recuperación, generación, TTS y audio cuando existan. Vencerlo cancela también reproducción pendiente; no deja `processing` indefinido. |
| `cancel_grace_seconds` | 2 | Espera máxima propuesta para limpieza cooperativa antes de aislar trabajo anterior; no retrasa su invalidación ni autoriza audio durante ese plazo. |

La actividad válida se mide con reloj monotónico del servidor para calcular duraciones. La fecha absoluta de expiración que se comunique al cliente es orientativa; no se confía en el reloj del navegador para autorizar operaciones. El esquema de sesión acota `idle_timeout_seconds` entre 15 y 3600 segundos; para el plazo global se propone un rango de 15 a 180 segundos en configuración futura. La gracia de limpieza es un parámetro interno independiente, no un plazo adicional de reproducción. Validar configuración positiva y coherente; si el plazo de solicitud supera al de inactividad, aplicar y probar la política explícita de expiración, sin renovar automáticamente la sesión por cada token o segmento de audio.

Reiniciar el contador de inactividad por una consulta o interacción deliberada, no por generación del modelo, animación, comprobación de salud o reintento automático de red. El timeout de una solicitud cancela ese turno y permite recuperación por texto en la sesión vigente; el timeout de inactividad expira toda la sesión. Sus efectos se ordenan como cualquier otro comando, evitando que una carrera reactive una sesión terminal.

## Concurrencia, reintentos y errores

La idempotencia aquí es una regla de aplicación, no una propiedad automática por elegir un método HTTP. El backend conserva en memoria una ventana acotada de identificadores y huellas de payload para reconocer reintentos; no guarda el texto completo en logs ni persiste historiales para resolverlos. Definir la ventana con la configuración de implementación y limitar su tamaño.

- Misma sesión, mismo `request_id` y mismo payload: no lanzar una segunda generación. Devolver el estado/resultante de esa operación mientras exista su registro y siga autorizada; no reproducir automáticamente audio otra vez.
- Mismo identificador y payload distinto: rechazar como `idempotency_conflict`; nunca tratarlo como modificación de la consulta inicial.
- Una consulta cancelada no se reinicia al recibir un reintento tardío: mantener la cancelación o informar que ya no está disponible; una consulta nueva necesita otro identificador y la época vigente.
- Un `command_id` ya aplicado con payload idéntico devuelve su acuse anterior sin repetir el cambio de época o crear una sesión adicional. Reconocer este caso antes de rechazar por una época que el propio comando ya cambió.
- Un acuse repetido no autoriza al frontend a reemplazar una sesión más reciente. El cliente compara la identidad/época devueltas y descarta información obsoleta.
- Si se pierde la conexión tras aceptar una operación, consultar/reintentar su identidad antes de crear otra. No asumir que «sin respuesta HTTP» equivale a «no se ejecutó».
- Al cerrar el proceso se pierden registros de reintento y sesiones; el cliente inicia una sesión nueva. No prometer deduplicación persistente entre reinicios.

| Situación | Código de aplicación propuesto | Tratamiento de transporte futuro |
| --- | --- | --- |
| Tipo/campo/límite inválido | `invalid_request` | Error de cliente, sin iniciar trabajo. |
| Kiosco desconocido | `invalid_request` con error de campo `kiosk_id` | Rechazar; el cliente no puede configurar instalaciones enviando texto. |
| Sesión terminada/no vigente | `session_conflict` o `session_not_found` | Requerir sesión nueva; no enviar contexto previo. |
| Sesión expirada | `session_expired` | Informar expiración y ofrecer inicio limpio. |
| Época esperada distinta | `stale_generation` | Conflicto de estado; sincronizar sin ejecutar comando obsoleto. |
| Solicitud distinta mientras hay otra activa | `request_in_progress` | Conflicto; no cola implícita. |
| ID reutilizado con otro payload | `idempotency_conflict` | Conflicto; requerir identidad nueva para operación nueva. |
| Dependencia caída o timeout | `service_unavailable` o `request_timeout` | Fallo controlado; cancelar turno y mantener opción de texto. |

La asignación concreta a rutas y códigos HTTP se fija en el contrato de API, sin declarar endpoints ya disponibles. Los errores anteriores usan el vocabulario de `error.schema.json`; las causas adicionales se describen en sus campos de detalle, sin inventar códigos distintos. En particular, los conflictos de estado se proponen con 409 y la expiración con 410 cuando exista un recurso previamente conocido. No revelar trazas internas, prompts, historial, rutas locales o fragmentos de contenido privado en errores. Una consulta sin evidencia es un resultado de conversación, no un fallo de infraestructura.

## Referencias, mapa, enlaces y estimaciones

Cancelar invalida también las acciones propuestas por una respuesta. Antes de mostrar un mapa o abrir un enlace, el backend valida que el destino esté permitido, la evidencia exista y la solicitud siga vigente; el frontend repite la comprobación de vigencia antes del efecto. Una cadena URL producida por el modelo no configura un destino ni autoriza una navegación por sí sola.

La ubicación actual procede de la configuración comprobada del kiosco y su referencia pública disponible, no de una invención del LLM. Si falta la ubicación exacta o el plano, mantener la orientación general acordada y no fabricar recorridos. Abrir un enlace externo necesita conexión aunque la respuesta de texto se haya obtenido offline.

Las citas conservan documento, versión y fragmento, además de fuente pública y localización. Para estimaciones se conserva su origen derivado y aviso de no confirmación; una cancelación no convierte un borrador en evidencia, ni una cita válida demuestra por sí sola fidelidad. Todo resultado usado en el historial debe haber superado validación de estructura, referencias y controles semánticos aplicables.

## Casos de aceptación para implementación posterior

| Caso | Secuencia de prueba | Resultado que deberá comprobarse |
| --- | --- | --- |
| Cambio de visitante | Generar → `new_query` → llega respuesta vieja | Sesión nueva limpia; no aparece texto/audio/mapa del visitante anterior. |
| Detención durante voz | Reproducir segmento → `stop_response` → TTS entrega otro | Audio detenido; segmento nuevo descartado; historial no incorpora turno interrumpido. |
| Fin antes de STT | Capturar → `end_session` → llega transcripción | Transcripción descartada; no inicia RAG en ninguna sesión. |
| Carrera entre fin y resultado | Aceptar cierre y fin de generación casi simultáneos | Solo el orden serializado decide; después de invalidar no hay nuevos efectos. |
| Doble envío | Enviar dos veces misma consulta/identidad | Una generación, sin reproducción duplicada. |
| Doble creación inicial | Dos operaciones de creación sin sesión previa | Se crea a lo sumo una sesión; la segunda recibe conflicto sin contexto. |
| Doble nueva consulta | Reintentar `new_query` con el mismo `command_id` | Una sesión nueva; el reintento no descarta el trabajo del visitante posterior. |
| Comando viejo | Recibir `stop_response` de una época anterior | No cancela una solicitud nueva. |
| Backend reiniciado | Mantener callback antiguo → reiniciar → iniciar sesión | Nueva identidad; callback anterior sin efectos, sin recuperación de conversación. |
| Inactividad durante fallo | Dependencia no responde y vence inactividad | Sesión expirada y controles recuperables; no queda trabajo publicable. |
| Caída de LivLiv | Avatar pierde conexión durante respuesta | Texto y controles siguen disponibles; recuperar avatar no revive audio cancelado. |
| Error de referencia/acción | Respuesta propone cita ausente o destino no permitido | Salida/acción rechazada de forma controlada; sin navegación arbitraria. |
| Fuente o ubicación faltante | Consulta de ubicación sin configuración/plano | Responder solo con la evidencia general disponible o abstenerse. |

Esta tabla es una especificación de pruebas; no se ejecutó ninguna sesión, inferencia, micrófono, reproductor o prueba en hardware real al redactarla. La validación de esquemas comprobará solo restricciones estructurales, no estas carreras ni la privacidad efectiva.

## Investigación y fuentes primarias

Consultadas el 2026-11-20. Se resumen conceptos, sin copiar código o implementar los estándares completos:

- [RFC 9110, HTTP Semantics, sección 9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#name-idempotent-methods), junio de 2022: referencia para distinguir efecto idempotente de una petición y reintentos de transporte. La deduplicación por identificadores descrita aquí es una decisión de la aplicación.
- [WHATWG DOM, aborting ongoing activities](https://dom.spec.whatwg.org/#aborting-ongoing-activities), Living Standard consultado: referencia al modelo de señal y algoritmos cooperativos de aborto. No demuestra cancelación de servicios, colas o dispositivos del kiosco.
- [RFC 9457, Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457.html), julio de 2023: referencia para errores legibles por máquinas y cuidado del detalle expuesto. La forma de error efectiva la concretan los contratos, sin declarar conformidad plena con el RFC.

Las fuentes RFC publican condiciones IETF Trust y WHATWG sus condiciones editoriales; solo se enlazan y parafrasean. Sus licencias no resuelven la licencia pendiente del repositorio, los personajes, modelos o voces. No se añaden frameworks ni paquetes con este documento.
