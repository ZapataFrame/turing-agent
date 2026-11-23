# Contratos de conversación — propuesta 1.0.0

Fecha: 2026-11-20. Estado: especificaciones M1-03/M1-04 en JSON Schema 2020-12. La API local aplica los contratos de sesión y conversación. En la sección de transporte se detallan las rutas implementadas.

## Problema y fundamentos

Una consulta cruza interfaz, recuperación, modelo y presentación. Cada frontera necesita tipos explícitos, correlación de la solicitud y errores predecibles. El esquema comprueba forma; la comprobación de sesión/evidencia determina si esa forma tiene autoridad para producir una respuesta visible.

- **Esquema:** restricciones de estructura, tipos, campos y límites, sin ejecutar instrucciones de documentos.
- **Contrato:** esquema más reglas de comportamiento, autorización y resultados esperados.
- **Precondición de generación:** `generation_epoch` indica qué trabajo sigue vigente. No acredita identidad del visitante; impide aplicar comandos/resultados obsoletos al estado actual.
- **Referencia de evidencia:** identifica documento, versión y fragmento realmente recuperados; la URL original permite inspeccionar su procedencia, pero no demuestra por sí sola fidelidad.
- **Acción tipada:** intención limitada sobre un recurso registrado. Una cadena de texto del modelo no es una URL autorizada ni código ejecutable.

Se conservan las decisiones de [fuentes públicas](../../decisions/0003-public-knowledge-corpus.md), [estimaciones históricas](../../decisions/0004-m1-scope-and-tentative-dates.md) y [formatos](../../decisions/0002-knowledge-formats.md).

## Investigación y alternativas

La investigación M1-R2 ya comparó JSON Schema, OpenAPI y tipos del framework. Para este incremento se usa JSON Schema 2020-12 porque permite fijar mensajes antes de elegir backend y comprobar ejemplos de forma independiente. OpenAPI se reserva para la definición de operaciones/transporte al crear la API; tipos exclusivos de un framework introducirían una dependencia no decidida. No se considera que esos formatos sean sustitutos equivalentes ni que el esquema garantice la lógica de sesión.

Fuentes primarias consultadas el 2026-11-20:

| Fuente | Versión consultada | Aplicación y límites |
| --- | --- | --- |
| [JSON Schema Core](https://json-schema.org/draft/2020-12/json-schema-core) | Dialecto 2020-12, documento junio de 2022 | Identificadores y referencias de esquemas; se usa un registro local de URN. Las condiciones del documento no son la licencia de un validador. |
| [JSON Schema Validation](https://json-schema.org/draft/2020-12/json-schema-validation) | Vocabulario 2020-12 | Campos obligatorios, tipos, límites y condiciones. `format` necesita comprobación habilitada en el validador; no comprueba acceso real a una URL. |
| [OpenAPI](https://spec.openapis.org/oas/v3.1.2.html) | 3.1.2 | Referencia para describir después la API HTTP; no se afirma que sea la versión más reciente ni que exista un servidor implementado. |

Los esquemas y casos técnicos se redactaron para este proyecto; no se copian implementaciones de terceros. Su licencia general sigue pendiente, igual que la del repositorio. Los esquemas no seleccionan dependencias del producto. El entorno aislado de validación de artefactos está fijado en tools/artifact-checks y documentado en CONTRIBUTING.

## Archivos y referencias locales

| Esquema | Responsabilidad |
| --- | --- |
| [common.schema.json](common.schema.json) | Definiciones comunes de versión, identificadores, generación, fechas y referencias de antecedentes. No representa un mensaje de API por sí solo. |
| [session-create.schema.json](session-create.schema.json) | Solicitar una sesión para un kiosco; sesión y generación las asigna el backend. |
| [session.schema.json](session.schema.json) | Estado y vencimiento de una sesión; solicitud activa solo mientras procesa. |
| [session-command.schema.json](session-command.schema.json) | Nueva consulta limpia, detener respuesta o terminar sesión, con precondición de generación. |
| [query.schema.json](query.schema.json) | Consulta de texto con correlación de sesión/solicitud, sin documentos aportados por el cliente. |
| [response.schema.json](response.schema.json) | Respuesta final de texto, estado, citas y acciones tipadas. No es un fragmento de streaming ni una confirmación de que terminó el audio. |
| [citation.schema.json](citation.schema.json) | Evidencia oficial pública o estimación no confirmada con antecedentes y método. |
| [action.schema.json](action.schema.json) | Mostrar mapa, ubicación o enlace público usando un recurso registrado. |
| [error.schema.json](error.schema.json) | Fallo controlado, código y mensaje sin stack trace o contenido privado. |

Todos los `$id` son identificadores `urn:upv-kiosk:contracts:<name>:1.0.0`, no sitios web ni enlaces oficiales inventados. Los `$ref` cruzados apuntan a esas URN. El validador debe registrar todos los recursos locales antes de evaluar y rechazar URN desconocidas; no descargar esquemas ni seguir enlaces de evidencia para validar su estructura.

## Límites de esta versión

Propuesta inicial, configurable dentro de los límites mediante política del backend; no son objetivos de rendimiento medidos:

- Identificadores opacos: 1–128 caracteres ASCII de letras/números y `. _ : -`, con primer carácter alfanumérico. No incluyen matrícula, nombre ni otro identificador personal.
- Texto de consulta: 1–2000 caracteres Unicode, al menos uno no blanco. El backend puede fijar un máximo menor; no puede sobrepasar el techo del esquema 1.0.0 sin versionarlo.
- Respuesta: hasta 8000 caracteres, ocho citas y cuatro acciones. Mensajes de error: hasta 500 caracteres.
- Generación: entero entre 1 y `9007199254740991`, para intercambio exacto con clientes JavaScript. Reinicio del proceso exige sesiones nuevas; la persistencia de conversaciones no se presupone.
- Inactividad: 15–3600 segundos; valor inicial propuesto 120. Presupuesto global de solicitud propuesto 60 segundos, configurable 15–180 en el backend e incluyendo las etapas que estén presentes hasta terminar o aislar la salida (también TTS/audio cuando existan). Limpieza/cancelación propuesta de hasta 2 segundos, sin afirmar una medición. El plazo se calcula y registra en el servidor, no se acepta como autoridad una hora enviada por el visitante.
- Fechas de mensajes: RFC 3339 en UTC con sufijo `Z`, comprobadas con `format` y la restricción explícita de zona. La publicación de una fuente puede ser `null` si se desconoce; no se inventa.

Especificación funcional y comprobaciones semánticas en [consulta y respuesta](../m1-query-response-contract.md) y [sesión/cancelación](../m1-session-and-cancellation.md). No se define todavía un endpoint que el usuario pueda ejecutar.

## Casos técnicos y verificación efectuada

[contract-cases.json](examples/contract-cases.json) contiene 31 casos con `case_id`, `schema_file`, `valid` y `payload`. `valid` significa exclusivamente el resultado estructural esperado. Los identificadores `fixture-*`, mensajes y periodos del año 2000 son datos técnicos para probar el contrato; no son documentos universitarios, estimaciones reales ni casos de evaluación de hechos institucionales. Una referencia técnica puede pasar el esquema y fallar después al resolverla contra un corpus real.

Se comprobó localmente con CPython 3.14.9 y `jsonschema` 4.26.0 ya disponible: `Draft202012Validator.check_schema` aceptó nueve esquemas y los 31 casos coincidieron con sus resultados esperados usando `FormatChecker` y un registro local de todos los `$id`. No se efectuaron peticiones de red al validar. Esto no fija el runtime del producto ni valida una aplicación. El entorno y [comandos reproducibles](../../../CONTRIBUTING.md#comprobaciones-de-artefactos-m1) se entregan con manifiesto/lockfile y registro URN local; se usan comprobadores de formato de la instalación preparada, no se presupone que existan en cualquier instalación mínima.

Cobertura negativa: consulta vacía, versión incorrecta, contexto/documentos inyectados por cliente, fuente no HTTPS, estimación sin antecedentes o etiquetada oficial, URL arbitraria en acción, enlace declarado falsamente offline, respuesta sin cita, abstención con acción, conflicto con evidencia insuficiente, error con traza, estado de sesión incoherente y cancelación sin solicitud objetivo.

Pendientes de M2–M4: implementación de API, configuración real del validador, pruebas de equivalencia con tipos del backend, sesiones concurrentes, resolución real de referencias, fidelidad, límites operativos y cancelación física de motores/audio. Una aprobación de esquemas no acredita esas capacidades.

## Transporte del prototipo local

El backend escucha en `127.0.0.1`. La interfaz usa el mismo origen.

| Método y ruta | Entrada y salida |
| --- | --- |
| GET `/api/health` | Identificador de kiosco, disponibilidad de servicios, catálogo de voces y galería de personajes con miniaturas. |
| POST `/api/sessions` | `session-create` → `session` (201). |
| POST `/api/query` | `query` → `response` o `error`. La respuesta incluye la expiración en `X-Kiosk-Expires-At`. |
| POST `/api/session-command` | `session-command` → `session`. |
| POST `/api/session-activity` | `session-activity` → 204 con `X-Kiosk-Expires-At`. Se usa tras interacción deliberada, no en sondeos. |
| POST `/api/reset` | Recuperación explícita de la interfaz tras perder la sesión. Exige origen local exacto y devuelve 204. |
| GET `/api/campus` | Dirección general y enlace externo del SIC si existe la versión aprobada que respalda el destino. |
| POST `/api/voice/transcribe` | WAV PCM mono. Correlación en cabeceras X-Schema-Version, X-Kiosk-Id, X-Session-Id, X-Request-Id y X-Generation-Epoch. Devuelve correlación y texto editable. |
| POST `/api/voice/speak` | Correlación de `query` y `voice_id` opcional del catálogo, sin `text`. Devuelve WAV de la última respuesta validada y el presupuesto restante en `X-Kiosk-Speech-Remaining-Ms`. |
| POST `/api/voice/intro` | Misma correlación de voz. Sintetiza la presentación fija del perfil con la voz seleccionada y devuelve WAV con el presupuesto de reproducción. |
| POST `/api/voice/sample` | Sintetiza la misma frase con la voz indicada en `voice_id`. Usa la correlación y cancelación de reproducción. |
| POST `/api/voice/finish` | Misma correlación de voz. Libera la reproducción activa y devuelve 204. |

Transcripción y síntesis son operaciones efímeras separadas. Cada una exige sesión y generación vigentes. La síntesis reserva la solicitud hasta el acuse del navegador o el vencimiento de su plazo. Las rutas del visitante no administran el corpus, motores o modelos.
