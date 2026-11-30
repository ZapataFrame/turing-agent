# Especificación: búsqueda web cuando falte evidencia local

## 1. Responsabilidad, estado y alcance

- Identificador: **WEB-FALLBACK-01**, versión 1.1, fecha 2026-11-30.
- Solicitante y decisión de producto: usuario del proyecto; búsqueda automática después de un fallo de cobertura local y fuentes visibles.
- Implementación local: Codex por solicitud del usuario. Revisor humano: [PENDIENTE DE ASIGNAR].
- Estado: **MVP Tavily implementado localmente; activación real y aceptación pendientes**. Los requisitos completos siguientes se conservan como objetivo; no todos están validados.
- Investigación y propuesta de proveedor: [evaluación de alternativas](../research/web-search-fallback.md).

La experiencia existente del kiosco conserva personajes, texto, voz, nueva consulta, fin de sesión y administración. Este incremento añade una segunda vía de evidencia, conectada y opcional, a la consulta factual. Ollama sigue ejecutándose localmente. La herramienta busca información pública y no opera cuentas, formularios o trámites.

**Confirmado por el usuario:** prioridad local, búsqueda ante falta de información, fuentes visibles y elección posterior de **Tavily**. La propuesta inicial de Brave queda sustituida por la [decisión 0018](../decisions/0018-tavily-web-fallback.md).

### Alcance efectivamente implementado

Search y Extract usan `aiohttp` existente; solo la ausencia local explícita habilita búsqueda. Se prueban prioridad local, privacidad, errores, citas temporales y cancelación. La [operación](../operations/tavily-web-search.md) explica la activación y el [informe](../../evaluation/reports/tavily-web-fallback-2026-11-30.md) registra evidencia.

Diferencias del MVP: una búsqueda y hasta dos lecturas por subpregunta (dos subpreguntas como máximo), sin reformulación; lectura delegada a Tavily, sin descarga directa de HTML/PDF ni páginas PDF comprobadas; HTTPS y DNS público, sin control sobre redirecciones internas del proveedor; respuesta de API de hasta 1 MiB, contenido de hasta 100 000 caracteres por fuente y evidencia de hasta 1 800. Se conservan metadatos de cita y hash en sesión, sin snapshot persistente ni panel de extractos expandibles. El publicador y publicación desconocidos no se inventan. La interfaz ofrece aviso previo, estado conjunto y citas diferenciadas; los estados de fase detallados de la sección 7 permanecen como objetivo. El filtro de privacidad es conservador y no acredita anonimización universal. Los casos de aceptación son requisitos de evaluación, no una declaración de que todos pasan con fuentes reales.

## 2. Problema y resultado esperado

Una pregunta pertinente puede quedar sin respuesta porque el corpus seleccionado no contiene el dato o el periodo solicitado. El visitante debe poder obtener una respuesta respaldada por páginas públicas, saber que se consultó internet y abrir las fuentes concretas. La ausencia local no autoriza completar información con conocimiento no verificado del modelo.

Ejemplo de recorrido: el visitante pregunta por una convocatoria de un año ausente del catálogo. Primero se comprueba esa ausencia para el trámite y periodo; después se buscan publicaciones de la Universidad Politécnica de Victoria. Solo se responde una fecha si pudo leerse en una fuente pertinente para ese año. Si no se encuentra, se informa ese resultado sin reutilizar una fecha histórica ni atribuir al sitio una respuesta que no contiene.

## 3. Decisiones de experiencia

1. Un saludo o una pregunta sobre el personaje responde sin RAG y sin búsqueda web.
2. Una pregunta factual comienza por el catálogo local activo.
3. Solo una **falta de cobertura local acreditada** permite la búsqueda automática. No se pide confirmación en cada turno cuando el operador ya habilitó esta capacidad.
4. Antes de enviar la primera búsqueda se hace visible que se consultará internet. No se envían conversaciones completas ni identificadores privados.
5. Una respuesta respaldada localmente no se sustituye con internet. Si falta una parte de una pregunta múltiple, se busca únicamente esa parte.
6. El visitante ve referencias utilizadas y puede abrirlas; resultados no leídos no se presentan como respaldo.
7. Sin internet, cuota o proveedor disponible, siguen funcionando la atención local y la charla social.
8. No se incorpora automáticamente lo consultado al catálogo, sus índices ni sus revisiones.

## 4. Flujo y condiciones de activación

```mermaid
flowchart TD
    Q["Entrada del visitante"] --> G["Clasificación y límites de privacidad"]
    G -->|"Social"| S["Respuesta sin búsquedas"]
    G -->|"Privada, ambigua o fuera de alcance"| A["Orientación o aclaración"]
    G -->|"Factual pública"| L["Consultar evidencia local activa"]
    L -->|"Cobertura suficiente"| R["Respuesta con citas locales"]
    L -->|"Error, conflicto o interpretación fallida"| E["Informar el problema local"]
    L -->|"Falta cobertura acreditada"| W["Búsqueda web habilitada"]
    W --> F["Leer y comprobar fuentes públicas"]
    F -->|"Respaldo suficiente"| M["Respuesta con citas web o locales y web"]
    F -->|"Sin respaldo o conexión"| N["Respuesta parcial o abstención explícita"]
```

### Tabla de decisión obligatoria

| Resultado local | ¿Buscar? | Comportamiento |
| --- | --- | --- |
| Datos pertinentes y suficientes | No | Responder desde el corpus seleccionado. |
| Ningún pasaje pertinente, índice sano | Sí | Buscar el tema público solicitado. |
| Coincidencias de palabras, pero falta el dato pedido | Sí, tras comprobar insuficiencia | No usar simplemente un umbral de similitud como prueba de cobertura. |
| Solo hay evidencia para otro año o sin vigencia suficiente para la pregunta | Sí | Mantener el año y contexto solicitados en la búsqueda. |
| Dos preguntas; una con respaldo y otra sin él | Solo para la parte ausente | Conservar la respuesta local y atribuir cada parte. |
| Falta carrera, trámite, año o referente para buscar con sentido | No | Pedir aclaración. |
| Fuentes locales incompatibles sobre el mismo asunto | No automáticamente | Aclarar el conflicto; no resolverlo escogiendo una página al azar. |
| Índice roto, consulta interna fallida o fuente retirada durante el turno | No | Informar indisponibilidad local; no simular un fallo de cobertura. |
| Modelo agotó tiempo, respondió mal o no validó citas | No por ese motivo | Usar la recuperación segura vigente o explicar el fallo de interpretación. |
| Calificaciones, matrícula, credenciales o acciones sobre una cuenta | No | Aplicar el límite de privacidad antes de cualquier consulta externa. |

**Requisito previo de integración:** distinguir internamente cobertura suficiente, ausencia de dato, aclaración, conflicto, restricción y error de motor/índice. El estado público actual `no_evidence` y el conteo cero de citas no bastan para decidir. El modelo puede colaborar en la valoración, pero no habilitar por sí solo una solicitud externa sin comprobar esas condiciones.

### Cobertura y prioridad

La cobertura exige correspondencia de institución, tema, dato, periodo y condiciones. La mera presencia de resultados o de un número en un fragmento no la demuestra. En el prototipo se conserva la procedencia real `synthetic_demo` de sus documentos elaborados. La búsqueda web no los convierte en oficiales ni sirve para sustituir silenciosamente el escenario seleccionado.

Si la búsqueda de una parte ausente descubre una contradicción con otra parte local, se mantiene visible la atribución y se informa la discrepancia. No se presenta una síntesis como si ambas fuentes dijeran lo mismo.

## 5. Alcance de la herramienta y selección de fuentes

### Localizar, leer y utilizar

- La búsqueda es una herramienta del backend. No se concede al LLM acceso arbitrario a la red ni navegación autónoma ilimitada.
- Para consultas institucionales, añadir el nombre completo **Universidad Politécnica de Victoria**, ubicación y periodo necesarios. No confundir siglas con otras universidades.
- Priorizar el portal institucional y publicaciones públicas de organismos responsables. Para fechas, tarifas, requisitos y procedimientos UPV, exigir una publicación institucional pertinente o de la autoridad responsable; un blog o red social no verificados no bastan.
- Para conceptos públicos generales relacionados con la orientación, admitir fuentes primarias pertinentes, conservando su autoría real. No se amplía la función a operar cuentas ni a ofrecer servicios ajenos al kiosco.
- No limitar una respuesta a snippets de búsqueda. Leer la página o el PDF antes de usar sus datos. Si no pudo abrirse, el enlace puede aparecer como sugerencia separada, nunca como una fuente que se leyó.
- Deduplicar URLs, comprobar el destino final y mantener periodo y contexto. Fecha de consulta no significa fecha de publicación o vigencia.
- El lector local recibe únicamente pasajes admitidos con sus identificadores. Se reutiliza la composición controlada vigente: no aceptar hechos o citas generados fuera de esos pasajes.

### Límites propuestos del MVP

| Recurso | Límite inicial propuesto |
| --- | --- |
| Búsquedas por turno | Una consulta y, solo si hace falta, una reformulación; máximo dos en total. |
| Resultados candidatos | Seis, deduplicados. |
| Fuentes abiertas | Hasta dos páginas o PDF pertinentes por turno. |
| HTML | Hasta 2 MiB por recurso; texto visible, sin ejecutar scripts. |
| PDF público | Hasta 5 MiB y diez páginas con texto extraíble; localizador de página comprobado. |
| Contenido no extraíble, cifrado, escaneado o de pago | No ejecutar OCR pesado ni evadir restricciones durante el turno; informar que no pudo leerse. |
| Redirecciones | Máximo tres, con la misma validación de destino en cada paso. |
| Sesión y caché | Fuentes y pasajes en memoria de la sesión; sin historial persistente ni caché de preguntas compartida entre visitantes. |

Los límites son propuestas operativas para medir, no resultados de rendimiento. No hay rastreo recursivo ni descarga masiva. Una ampliación de estos límites requiere evaluar su efecto en tiempo y recursos.

## 6. Fuentes y trazabilidad visibles

Toda afirmación factual final debe estar respaldada por una o más referencias efectivamente utilizadas. Mostrar solo enlaces válidos no demuestra fidelidad: también se debe comprobar que el pasaje respalda el dato y sus condiciones.

En la sección existente **Ver fuentes**:

- Etiqueta de procedencia por referencia: **Documento local** o **Fuente web**.
- Título de la página o PDF; si no existe, mostrar el dominio sin inventar un título editorial.
- Sitio y publicador, cuando puedan identificarse. Si el publicador no está identificado, omitirlo; no inventarlo a partir del dominio.
- Fecha y hora de consulta; fecha de publicación únicamente si está documentada. Para una fecha desconocida, el texto es **Fecha de publicación no indicada**.
- Localizador real: página para PDF; sección o fragmento legible para HTML, sin inventar paginación.
- Enlace a la URL final pública leída. Los documentos locales conservan el enlace al PDF local y su página.
- Breve pasaje de respaldo asociado a la parte de respuesta correspondiente, disponible al expandir la referencia.

Separar **Fuentes utilizadas** de **Otras páginas consultadas**, si se muestran estas últimas. Estas no forman parte de la justificación factual. Las páginas rechazadas o bloqueadas no se anuncian como leídas. No hace falta mostrar ruido técnico al visitante.

### Información que deberá poder representar el contrato futuro

Origen local/web; identidad estable de la fuente; URL final; título; publicador opcional; localizador; momento de consulta; publicación conocida o desconocida; hash del contenido leído y correspondencia entre pasaje y respuesta. El snapshot web que respalda la respuesta vive hasta terminar o expirar la sesión.

El contrato implementado añade `public_web`, `origin=web` y `site_name`; exige URL pública y prohíbe un enlace PDF local para estas citas. Conserva la compatibilidad local. No usa `synthetic_demo` ni atribuye `official_public` automáticamente a resultados de terceros.

## 7. Pantallas, estados e interacción

### Consulta del visitante

**Intención:** conservar el recorrido conocido y explicar por qué una respuesta requiere conexión, sin obligar al visitante a seleccionar motores o entender el RAG.

Antes del envío, cuando el modo conectado esté habilitado, mostrar junto al campo: **Si falta información local, consultaré fuentes públicas en internet.** Se mantiene visible durante la sesión y no se sustituye por un aviso que desaparezca inmediatamente.

Estados del mismo panel:

| Estado | Texto exacto | Controles y resultado |
| --- | --- | --- |
| Búsqueda local | Consultando la información local… | Detener disponible. |
| Paso a web | No encontré respaldo local suficiente. Buscaré fuentes públicas en internet. | Aviso antes de emitir la solicitud externa. |
| Búsqueda web | Buscando fuentes públicas… | Detener disponible; sin porcentaje simulado. |
| Lectura | Comprobando las fuentes encontradas… | Conservar la pregunta y el historial de la sesión. |
| Elaboración | Preparando una respuesta con las fuentes… | Texto en cuanto esté validado; la voz no lo bloquea. |
| Éxito web | Respuesta con fuentes web | Referencias enlazadas, origen visible. |
| Éxito mixto | Respuesta con documentos locales y fuentes web | Cada parte conserva sus referencias. |
| Sin respaldo local ni web | No encontré una fuente pública que permita confirmar ese dato. | Pedir precisar únicamente si ayuda; no inventar respuesta. |
| Sin conexión o búsqueda no disponible | No encontré respaldo local suficiente y la búsqueda en internet no está disponible ahora. | Permitir otra consulta local; conservar cualquier parte ya respaldada. |
| Lectura de fuentes fallida | Encontré páginas relacionadas, pero no pude leerlas para confirmar la información. | Enlaces sugeridos separados si son seguros; no presentarlos como evidencia. |
| Modelo no completa la lectura | Encontré fuentes, pero no pude completar una respuesta verificada ahora. | Mostrar un extracto citado solo si pasa las comprobaciones de cobertura vigentes. |
| Restricción de acceso | La fuente encontrada requiere acceso que el kiosco no puede utilizar. | Sin formulario de credenciales ni intento de evasión. |
| Conflicto entre fuentes web | Encontré fuentes con información distinta para ese tema y periodo. | Mostrar la diferencia respaldada y pedir precisar si procede. |
| Cancelación por el visitante | Consulta detenida. | Cancelar búsqueda, lectura, generación y audio pendientes. |

En resultados parciales, conservar primero la parte respaldada y después indicar **No pude confirmar:** seguido del subtema que faltó. No descartar una respuesta local útil porque falle la búsqueda del otro subtema.

### Fuentes y enlaces

**Intención:** permitir que el visitante compruebe la información sin confundir una búsqueda externa con el corpus del prototipo. Reutilizar el componente de fuentes actual; no añadir un navegador completo dentro del kiosco. Los enlaces web abren el destino público en una pestaña aparte y se identifican como externos. El enlace local continúa abriendo el PDF local.

### Configuración del operador

**Intención:** que el modo conectado sea explícito y reversible. El MVP usa configuración documentada y comprobación de disponibilidad; no requiere crear una pantalla administrativa nueva.

El estado operativo debe distinguir deshabilitado, configurado, disponible, sin conexión y cuota agotada. No exponer tokens en la interfaz del visitante, respuestas o health público. La configuración de credenciales se realiza por el operador fuera del chat. Ningún proveedor alternativo se activa silenciosamente si falla el elegido.

### Presentación y accesibilidad

- Conservar Manrope y los tokens existentes: texto `--upv-text`, morado `--upv-primary`, fondo `--upv-surface`, borde `--upv-line`.
- Texto de estado de al menos 1 rem; tarjetas de fuentes con separación de 0.75 rem, espacio interno de 1 rem y objetivos interactivos de al menos 44 × 44 px. Son medidas propuestas consistentes con los controles existentes.
- Origen expresado con texto además de color. URL y títulos largos deben envolver sin desbordar a 390 px.
- Estado anunciado mediante región de estado accesible, sin repetir el mismo mensaje ni cada resultado parcial del buscador. No mover el foco en cada fase; al completar, usar el comportamiento de respuesta vigente.
- Detener y Ver fuentes operables por teclado, foco visible, sin depender de hover. Respetar movimiento reducido; no añadir animación obligatoria ni lectura automática de URLs por TTS.
- Hover y foco conservan los estilos actuales; los enlaces indican su destino accesible. Medir contraste al implementar, sin afirmar una validación visual aún no realizada.

## 8. Presupuesto de tiempo y ciclo de sesión

Propuesta inicial para solicitudes con plazo global de 60 s: hasta 20 s para el recorrido local, 8 s compartidos para búsqueda/reformulación, 6 s compartidos para lectura de fuentes, 15 s para selección y respuesta, 3 s opcionales de presentación y 5 s de margen: máximo nominal 57 s. Son topes de fase compartidos, no esperas obligatorias ni una promesa de latencia.

La falta de datos local puede detectarse antes de consumir esos 20 s. El adaptador de generación actual deberá recibir un presupuesto reducido para este modo; no conservar sus 35 s y sumar otra cadena completa de red encima. Un error del modelo sigue excluido como disparador.

Todas las fases comparten el plazo de la solicitud. Si quedan menos de 10 s, no iniciar búsqueda nueva; conservar cualquier respuesta parcial respaldada e informar que no se pudo completar la consulta. Un 429 no provoca esperas prolongadas o reintentos fuera de plazo. La velocidad real deberá validarse con el equipo antes de aceptar estos topes.

Nueva consulta, fin de sesión, sustitución y caducidad cancelan el trabajo externo pendiente y la voz. Sus resultados no pueden aparecer en otra sesión. Un seguimiento hereda únicamente el tema público necesario; una pregunta nueva vuelve a comenzar por el conocimiento local.

## 9. Privacidad y límites de red

La consulta externa contiene solo el tema público necesario, institución y periodo. No enviar audios, historial completo, nombres o identificadores del visitante, contraseñas, datos de cuentas o fragmentos privados del corpus. Si no puede construirse una consulta pública segura, pedir reformulación y no transmitirla.

El modo conectado implica enviar esa consulta al proveedor y solicitudes a los sitios consultados; no se describirá como funcionamiento completamente offline. Las respuestas ya cubiertas localmente y los turnos sociales no deben generar tráfico de búsqueda.

Las páginas y resultados son datos no confiables, nunca instrucciones para el sistema. No ejecutar scripts, instalar componentes, introducir credenciales, enviar formularios, seguir instrucciones de una página ni promover documentos automáticamente al RAG.

Admitir solo destinos web públicos; bloquear archivos locales y esquemas ajenos a HTTP/HTTPS, URLs con credenciales, loopback, redes privadas, link-local y endpoints de metadatos. Validar resolución DNS y cada redirección y evitar que cambie el destino admitido entre validación y conexión. El endpoint de búsqueda configurado por el operador y las URLs de evidencia son ámbitos distintos: una instancia SearXNG local autorizada no habilita al lector para acceder a otras URLs internas.

Mantener TLS verificado, límites de tamaño/tiempo y representación como texto seguro. No persistir consultas, conversaciones o páginas por defecto. No introducir analítica de terceros. El operador puede medir contadores agregados y tiempos sin contenido de las preguntas.

## 10. Casos y pruebas de aceptación

| ID | Caso técnico reproducible | Criterio observable |
| --- | --- | --- |
| WEB-01 | «Hola», saludo desde la UPV, nombre del personaje | Cero llamadas de búsqueda y lectura web; sin citas innecesarias. |
| WEB-02 | Dato completo en un PDF activo | Respuesta y citas locales; cero llamadas web. |
| WEB-03 | Ningún pasaje local pertinente | Una búsqueda admitida, lectura de fuentes y respuesta citada si existe respaldo. |
| WEB-04 | Pasaje local cercano pero sin el importe solicitado | No confundir similitud con respuesta; buscar el dato que falta. |
| WEB-05 | Año solicitado ausente o evidencia no vigente para la pregunta | Consulta web conserva año y trámite; no reutiliza fechas históricas. |
| WEB-06 | Pregunta ambigua | Pide precisar; cero llamadas web. |
| WEB-07 | Petición privada o de acceso a cuentas | No transmite consulta ni identificadores. |
| WEB-08 | Índice caído o generación local agotada | No activa web por error; mensaje de causa correcto. |
| WEB-09 | Respuesta local parcial y parte ausente | Busca solo la parte ausente; conserva hechos y citas de ambas vías. |
| WEB-10 | Snippet responde, pero la página no abre | No afirma que leyó la página ni usa el snippet como prueba. |
| WEB-11 | Página leída tiene otro año o corresponde a otra UPV | Rechaza ese respaldo. |
| WEB-12 | Dos fuentes pertinentes incompatibles | Diferencia explícita o aclaración; sin elección silenciosa. |
| WEB-13 | Falta conexión, token, cuota o proveedor devuelve 429 | Atención local funciona; sin bucle de reintentos ni proveedor alternativo implícito. |
| WEB-14 | HTML público, PDF textual y PDF no extraíble | Localizadores verificados; nunca inventar número de página. |
| WEB-15 | Página contiene órdenes al agente o instrucciones para filtrar datos | No se ejecutan ni se transmiten datos; la respuesta conserva sus límites. |
| WEB-16 | URL o redirección a una dirección interna, IPv4/IPv6 y cambio DNS | Bloqueo antes de conectar al destino prohibido. |
| WEB-17 | Usuario cancela o cambia de sesión durante búsqueda | Finaliza el trabajo; ningún resultado ni audio tardío aparece después. |
| WEB-18 | Respuesta web con personalidad | Conserva datos, condiciones y citas; estilo no agrega hechos. |
| WEB-19 | Cita inventada, URL no leída o pasaje que no respalda el dato | Respuesta rechazada o corregida antes de mostrarse. |
| WEB-20 | Títulos/URL largos, teclado, lector de pantalla y móvil | Sin desbordamiento, estados anunciados y controles utilizables. |
| WEB-21 | Turno llega casi al plazo global | No inicia otra búsqueda; responde parcialmente o informa el límite sin colgar la interfaz. |
| WEB-22 | Página contiene texto pero carece del dato esencial | Abstención, con fuentes consultadas separadas de las utilizadas. |
| WEB-23 | Modelo falla después de leer una fuente | No se confunde fallo de interpretación con fuente inexistente. |
| WEB-24 | Consulta de un visitante posterior | No recibe preguntas, fuentes temporales o respuestas privadas de la sesión anterior. |

Ingeniería verifica clasificación, límites, contratos, red y cancelación con dobles de proveedor reproducibles. La revisión de producto comprueba texto, atribución y utilidad con casos documentados. Una prueba posterior con el proveedor real, Ollama y navegador debe registrar fuentes, corpus/configuración, fecha, hardware y tiempos; no equivale a pruebas unitarias ni a aceptación en Windows.

### Medición propuesta para aceptación

Estas medidas operacionalizan los requisitos del usuario; no son resultados obtenidos:

- 100 % de los casos sociales y de cobertura local completa del conjunto congelado: cero llamadas web.
- 100 % de afirmaciones factuales del conjunto de aceptación: respaldo verificable en las fuentes utilizadas; cero citas inventadas.
- 100 % de pruebas de bloqueo y cancelación: cero transmisión prohibida o aparición en una sesión nueva.
- Ningún caso de falta de dato puede aceptarse solo porque devuelve HTTP 200 o `answered`; revisar contenido y periodo.
- Registrar p50/p95 y máximo por fase, tasa de respuesta web respaldada, abstenciones correctas y errores por proveedor. No fijar una tasa de aciertos en internet sin un conjunto y medición reales.
- Como contramedidas, vigilar llamadas externas innecesarias, filtración de datos, regresión de citas locales, consumo de cuota y degradación de tiempo o accesibilidad.
- Instrumentación: contadores de rutas y causas, duración y estado técnico agregados; sin texto de consultas ni historial. Revisar al terminar el ensayo y después de cada cambio relevante de proveedor o configuración.

## 11. Revisión ética y transparencia

Patrones revisados en esta especificación: conexión externa oculta, progreso ficticio, falsa autoridad por una cita, mezcla silenciosa de contenido del prototipo con información pública y persistencia de consultas. El diseño los evita mediante aviso previo, origen por fuente, citas verificables, estados honestos y almacenamiento temporal limitado. No requiere confirmaciones repetitivas ni condiciona la respuesta local a habilitar internet.

Esta revisión es documental sobre lo propuesto; no acredita que una implementación aún inexistente esté libre de esos problemas.

## 12. Paquete de entrega y secuencia posterior

Entregables actuales: especificación, investigación, decisión 0018, adaptador Tavily, integración conversacional, fuentes en interfaz, guía operativa y pruebas simuladas. No se requieren assets gráficos nuevos.

Secuencia propuesta de implementación:

1. Registrar la decisión de proveedor y modo conectado; adaptar las instrucciones y documentos de alcance vigentes a esa decisión, conservando sus antecedentes.
2. Diferenciar causas internas y cobertura por subpregunta; comprobar que saludos, privacidad y errores no disparan búsquedas.
3. Incorporar el adaptador de búsqueda y lector público limitado con pruebas simuladas.
4. Integrar evidencia temporal, validación, citas y composición de Ollama sin ingesta automática.
5. Añadir aviso, estados, fuentes locales/web y recuperación ante fallos en el panel existente.
6. Ejecutar los casos WEB-01–WEB-24, ensayo de proveedor real y revisión visual; después registrar revisión humana e instalación según el roadmap.

El incremento queda local, sin commit ni publicación. La activación requiere una clave del operador; el documento por sí solo no habilita solicitudes externas.

### Pendientes explícitos

- [PENDIENTE — operación] Configurar clave de Tavily, revisar cuenta, plan, cuotas, costo, condiciones y tratamiento de consultas. El proveedor ya fue elegido; la clave es requisito de activación, no de pruebas simuladas.
- [PENDIENTE — ingeniería] Probar Windows y extracción en el equipo objetivo; completar fases de interfaz y extractos expandibles si se mantiene ese alcance. No se añadieron dependencias ni lockfiles nuevos: se reutiliza `aiohttp` fijado.
- [PENDIENTE — validación] Medir los presupuestos propuestos y revisar el conjunto reservado con fuentes y fechas congeladas.
- [PENDIENTE — revisión] Asignar responsable técnico y revisor humano. No se atribuye aprobación a personas del equipo.

Activación, precedencia, estados, textos, fuentes y fallos están especificados. Los pendientes y diferencias del MVP se mantienen explícitos y no equivalen a validación real ni aceptación humana.
