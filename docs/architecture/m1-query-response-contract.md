# M1-03/M1-04 — Consulta, respuesta y evidencia

Versión propuesta: `1.0.0`, 2026-11-20. Estado: especificación y esquemas verificables para revisión; no implementa una API, RAG o servidor de sesiones. Los [esquemas](contracts/README.md) son la definición estructural. El comportamiento descrito aquí debe aplicarse después en el backend y probarse con servicios reales.

## Fronteras y secuencia

```text
Interfaz → crear sesión → backend asigna sesión/generación
Interfaz → consulta correlacionada → validar forma y sesión
Backend → recuperación local → evidencia con procedencia
Ollama → propuesta de texto/estado/citas/acciones
Backend → validar forma, referencias, estado y fidelidad
Interfaz → texto/citas/acciones permitidas para solicitud vigente
```

La interfaz no envía documentos, instrucciones de sistema, identidad estudiantil ni URLs para ejecutar. El backend construye el contexto a partir del corpus seleccionado. El texto del visitante y los documentos son datos de la consulta, no instrucciones con permiso para cambiar políticas o lanzar operaciones.

## Mensajes y correlación

| Mensaje | Campos obligatorios | Efecto previsto |
| --- | --- | --- |
| Crear sesión | `schema_version`, `kiosk_id` | Backend asigna `session_id` nuevo y `generation_epoch`; una sesión activa por kiosco. Si ya existe, requiere reemplazo explícito, no mezclar visitantes. |
| Consulta | `schema_version`, `kiosk_id`, `session_id`, `request_id`, `generation_epoch`, `text` | Admite un trabajo activo; valida inactividad, precondición y límites antes de recuperar o generar. |
| Estado de sesión | Versión, kiosco, sesión, generación, `state`, `created_at`, `expires_at`, `idle_timeout_seconds` | Informa el estado `ready`, `processing`, `ended` o `expired`; `active_request_id` solo existe en `processing`. |
| Respuesta | Misma correlación que consulta, `status`, `text`, `citations`, `actions`, `completed_at` | Resultado final de texto validado; solo se presenta si sigue perteneciendo al trabajo vigente. |
| Error | `schema_version`, `error_id`, `code`, `message`, `retryable`; correlación opcional cuando sea válida | Resultado de error controlado; no se disfraza como una respuesta con evidencia. |

La correlación es la tupla `(kiosk_id, session_id, request_id, generation_epoch)`. El backend guarda un plazo global por solicitud (incluyendo TTS/reproducción cuando existan) y lo comprueba contra su propio reloj. `completed_at` describe cuándo se produjo el resultado, pero no autoriza publicar después del plazo o sobre una sesión distinta. La interfaz debe volver a comprobar la tupla antes de mostrar texto o reproducir audio.

`request_id` y `command_id` son claves de idempotencia técnicas. Repetir la misma clave con la misma solicitud vigente puede devolver el resultado/ACK ya registrado sin repetir generación o cancelación; reutilizarla con otro contenido es `idempotency_conflict`. Un reintento no resucita una sesión cerrada ni una generación cancelada. El almacenamiento temporal de control no implica persistir texto o audio en disco. Crear sesión no incluye `command_id`: una repetición mientras ya exista una sesión activa devuelve `session_conflict`, no crea otra ni revela contexto. Dos creaciones concurrentes deben producir a lo sumo una sesión; la recuperación de interfaz no puede recuperar por defecto la conversación del visitante anterior.

## Estados de respuesta

| `status` | Forma exigida | Significado y regla semántica |
| --- | --- | --- |
| `answered` | Una o más citas; acciones opcionales | Cada afirmación institucional debe estar respaldada. Se permite responder una parte y declarar que falta evidencia para el resto, sin completar vacíos. |
| `no_evidence` | Sin citas ni acciones | No hay evidencia suficiente para responder. Ausencia de evidencia no significa que un servicio no exista o una inscripción esté cerrada. |
| `needs_clarification` | Pregunta de precisión; sin acciones; citas opcionales | Varias interpretaciones requieren que el visitante precise. No elegir una ubicación o persona arbitrariamente. |
| `conflict` | Al menos dos citas y ninguna acción | Las evidencias son incompatibles y no hay regla editorial que resuelva el conflicto. Dos citas por sí solas no prueban contradicción: esa relación se evalúa aparte. |

Una estructura inválida, cita inexistente, acción no autorizada o fallo del motor produce un error según la política acotada de M4; no se inventan referencias para que el esquema pase. No se establece aquí un reintento infinito ni se garantiza que el modelo siempre produzca la forma correcta.

## Citas y estimaciones

Cada cita incluye `citation_id`, documento/versión/fragmento, `title`, `publisher`, `consulted_at`, `published_on` o `null`, `source_location` y `validity`. Los identificadores locales deben resolver en la versión de corpus usada por esa solicitud.

- **`official_public`:** exige `source_url` HTTPS del original y vigencia `current`, `historical` o `unknown`; no admite objeto `estimate`. La fecha de consulta no demuestra que el contenido esté vigente.
- **`estimate`:** exige vigencia `unconfirmed`, fecha de publicación oficial `null`, etiqueta exacta «Estimación no confirmada», método, inicio/fin del periodo estimado y al menos un antecedente con documento/versión/fragmento/URL. No admite `source_url` en la raíz de la cita para evitar presentar el intervalo derivado como publicación oficial. Las URL de antecedentes se conservan en `basis_references`.

La etiqueta y la condición no confirmada deben presentarse de forma visible y audible cuando la respuesta use una estimación. Su ausencia del texto propuesto debe corregirse en una plantilla controlada o rechazarse antes de presentar, no confiar solo en que exista metadata oculta. Los valores de intervalos y la suficiencia del método requieren revisión de corpus: los ejemplos del esquema no generan una estimación real.

Para cada referencia, el backend debe comprobar documento/versión/fragmento vigentes en el índice, pertenencia a los fragmentos recuperados para esta solicitud y correspondencia entre URL/metadatos y fuente catalogada. Para antecedentes de una estimación se requiere también su pertenencia al corpus seleccionado y cadena de derivación. Una cita con ID conocido puede ser semánticamente falsa si el texto no se deduce de ella.

## Acciones permitidas

Las únicas acciones de esta versión son `show_map`, `display_location` y `open_external_link`. Tienen `action_id`, `target_id`, `citation_ids` y `requires_network`; no contienen una URL libre, HTML, scripts, rutas del sistema ni comandos.

El backend resuelve `target_id` contra un catálogo de recursos autorizados y comprueba que las citas de la acción pertenecen a la respuesta. El modelo no puede registrar recursos ni decidir destinos arbitrarios. `open_external_link` declara `requires_network: true`; mostrar mapa/ubicación local declara `false`, pero solo se habilitan si existe el recurso real y está disponible. Un mapa ausente produce un límite explícito, no un plano inventado.

Abrir un enlace requiere interacción del visitante; mostrarlo no garantiza conexión ni envía la consulta a otra web. El alcance inicial utiliza dirección general del campus y enlaces públicos: el contrato admite un mapa real posterior sin afirmar que ya existe.

## Sesión, nueva consulta y cancelación

Una sesión es el contexto temporal de un visitante. `new_query` crea un `session_id` nuevo, limpia contexto y reemplaza explícitamente la sesión anterior; `end_session` termina sin abrir otra. `stop_response` detiene el trabajo activo conservando la sesión y los turnos anteriores completos, sin incorporar el turno cancelado.

Cada comando incluye `command_id` y `generation_epoch` como precondición. `stop_response` exige el `request_id` objetivo; `new_query` y `end_session` no lo aceptan. Al invalidar trabajo por detener, reemplazar, terminar o expirar, el backend incrementa la generación e invalida colas/resultados de la tupla anterior. Durante una solicitud se conserva su generación. Los turnos consecutivos se distinguen además por `request_id` activo.

`processing` abarca generación y, cuando existan, TTS/cola/reproducción; no volver a `ready` solo porque acabó el LLM si queda audio de esa solicitud. La cancelación debe señalizar captura, transcripción, generación, síntesis y reproducción; si un motor no puede detenerse inmediatamente, su resultado se descarta y nunca pasa a la sesión siguiente. El reinicio del proceso crea sesiones nuevas y no restaura conversaciones anteriores.

Para una segunda consulta distinta mientras hay trabajo activo, responder `request_in_progress` en vez de encolarla implícitamente. La máquina de estados y las carreras de comandos se detallan en [sesión y cancelación](m1-session-and-cancellation.md) y requieren pruebas adicionales de implementación; comprobar forma de mensajes no las acredita.

## Validación semántica del backend

JSON Schema no basta para comprobar estas condiciones:

1. Kiosco válido, una sesión activa y coincidencia con la sesión actual; reloj de servidor y plazo de inactividad/solicitud completa.
2. Precondición de generación, solicitud activa, idempotencia y descarte de callbacks/ACK/resultados tardíos.
3. Identificadores de citas/acciones únicos, existencia de recursos, versiones y pertenencia a la recuperación de esa solicitud.
4. Procedencia oficial frente a derivación estimada; orden cronológico de intervalos y coherencia del método/antecedentes.
5. Correspondencia de afirmaciones con evidencia, contradicciones y ausencia de instrucciones ejecutadas desde documentos.
6. Destinos públicos catalogados: esquema HTTPS por sí solo no excluye credenciales en URL, redirecciones no aprobadas o contenido privado. No seguir destinos desconocidos para validar una salida.
7. Texto y controles disponibles al fallar avatar/micrófono; audio de sesión anterior eliminado; ausencia de conservación de conversaciones por defecto.

Estas comprobaciones se implementarán con las reglas de API, recuperación y sesión; no se atribuye su ejecución a los esquemas.

## Errores y transporte propuesto

| Código | Situación | Correspondencia HTTP propuesta, pendiente de API |
| --- | --- | --- |
| `invalid_request`, `unsupported_schema_version` | Campos, tipos, límites o versión no aceptados | 400 |
| `session_not_found` | Identificador desconocido | 404 |
| `session_expired` | Sesión vencida por inactividad | 410 |
| `session_conflict`, `stale_generation`, `request_in_progress`, `idempotency_conflict`, `request_conflict` | Estado/precondición incompatible, incluido intentar reutilizar una sesión terminada | 409 |
| `request_cancelled` | Trabajo invalidado antes de entregar | 409; no publicar como respuesta nueva al visitante siguiente |
| `request_timeout` | Se agotó presupuesto global de la solicitud | 504 |
| `evidence_unavailable`, `service_unavailable` | Índice/modelo/servicio no listo | 503 |
| `invalid_reference`, `invalid_action`, `invalid_output` | Salida del modelo rechazada | 502 |
| `internal_error` | Fallo inesperado | 500 |

El mensaje debe explicar cómo continuar sin exponer prompts internos, trazas, secretos o texto de otra sesión. `retryable` describe si repetir puede ser útil, no autoriza reintentos ilimitados. Cada reintento requiere sesión vigente y límite de espera. Un corpus que no respalda la pregunta produce `no_evidence`; un índice corrupto o ausente produce error, no una abstención engañosa.

## Aceptación y alcance de la comprobación

Hay ejemplos estructurales válidos/invalidos para cada mensaje en [casos técnicos](contracts/examples/contract-cases.json). Se comprobó la metavalidez de los nueve esquemas y coincidencia de 31 resultados usando registro local, `Draft202012Validator` y `FormatChecker`; son pruebas de contrato, no de un servidor en funcionamiento.

M1-03/M1-04 estarán listos para integración cuando esta definición y sus casos sean revisados. Quedan para implementación pruebas de consultas concurrentes, expiración con reloj controlado, cancelación en cada etapa, sesiones sucesivas, referencias reales y estimaciones con fuentes suficientes. No se afirman rendimiento, exactitud institucional, funcionamiento offline o aceptación humana por validar estos archivos.
