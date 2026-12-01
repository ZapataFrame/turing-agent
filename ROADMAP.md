# Roadmap

Plan de desarrollo del prototipo de kiosco UPV con LivLiv Player, Ollama y un corpus documental de prototipo con procedencia registrada. El kiosco local sirve atención y administración en una aplicación y recupera evidencia de su catálogo PDF. M1 mantiene su corpus JSON de demostración, con revisión pendiente. La instalación en el equipo objetivo y la aceptación del producto siguen pendientes.

## Estado de la rama local

- M1: [corpus y contraste](evaluation/reports/m1-local-audit.md) con decisiones humanas pendientes y estimación de inscripción en borrador.
- M2–M4: [runtime local](docs/operations/local-kiosk.md), [catálogo PDF híbrido](docs/architecture/unified-knowledge-workflow.md) y [conversación con sesiones](docs/research/m4-text-conversation.md) implementados. El [ensayo de ingesta y recuperación](evaluation/reports/local-pdf-rag-execution.md) registra sus resultados y límites.
- M5–M7: interfaz local, ubicación general con fuente, voz neuronal opcional, control de volumen y LivLiv 0.5.1 con selección e importación local de personajes. El jaguar y las voces por personaje están implementados; la orientación interior del campus sigue pendiente.
- M8–M9: supervisor local y [validación técnica local](evaluation/reports/kiosk-local-validation.md). Instalación y evaluación humana en Windows objetivo pendientes.

La recolección de PDFs cuenta con un [descargador local](docs/operations/public-pdf-collection.md) que conserva el inventario y las capturas fuera del corpus activo. Descargar no acredita revisión, vigencia ni cierre de M1.

Incremento local del 2026-11-26: [cuatro personalidades de presentación](evaluation/reports/character-personalities-2026-11-26.md) implementadas con saludos y acompañamiento propios; conservan evidencia y citas. Validación técnica con motores simulados y navegador; aceptación humana de estilo y voz pendiente.

## Estado funcional actualizado — 28 de noviembre de 2026

Las casillas marcadas reflejan implementación disponible y entrega documental; no cierran por sí solas la aceptación del milestone ni acreditan operación en el equipo Windows definitivo.

| Área | Implementado | Pendiente funcional |
| --- | --- | --- |
| Corpus | 38 LaTeX integrados por PR #23 y 38 PDF activos en el catálogo local; siete PDF antiguos retirados | Mantener coherencia de entidades y versiones; revisión y casos de M1-06–M1-08 |
| Recuperación | Ingesta Docling, índice híbrido, citas, publicación y retirada | Duración, materias por cuatrimestre y estadías ya leen filas por carrera y admiten abreviaturas; ampliar cobertura de otras consultas y diagnosticar indisponibilidad de embeddings |
| Conversación | Sesiones, historial acotado, cancelación, validación de citas y abstención | Mejorar cobertura de preguntas con el corpus completo |
| Consultas rápidas | Comparten el flujo de conversación. La dirección general del campus cita la ficha del SIC; las demás consultan el catálogo PDF | Comprobar su cobertura con el corpus y el modelo local |
| Presentación | Entrada escrita, TTS, personajes y jaguares, voces asociadas y recuperación de controles | Orientación interior con edificios, destinos y ubicación del kiosco |
| Operación | Lanzador manual, supervisor, administración e inactividad | Instalación permanente, inicio automático y navegador en modo kiosco en el equipo definitivo |
| Entrega | Fuentes documentales en main | Publicar los ajustes locales de ingesta del prototipo, consultas rápidas y experimentos de PDF/embeddings |

La entrada por micrófono continúa fuera del alcance desde la decisión 0014. Las tareas históricas de STT no representan funciones pendientes del producto actual. Los ensayos, revisiones y aceptación se conservan pendientes donde corresponde.

Corrección local del 28 de noviembre de 2026: [recuperación académica y seguimientos](evaluation/reports/academic-retrieval-2026-11-28.md) implementada y comprobada por API con el corpus activo. Los casos de las capturas ya tienen respuesta con citas; su publicación y la aceptación general siguen pendientes.

Corrección general local del 28 de noviembre de 2026: [planificador y lectura de campos](docs/decisions/0016-query-planning-and-explicit-fields.md), con [repetición de consultas coloquiales](evaluation/reports/general-retrieval-fix-2026-11-28.md). Se recuperan datos explícitos, listas completas y contexto de oficinas/carreras; se mantienen pendientes la evaluación reservada y el diagnóstico del recorrido general de embeddings/modelo.

Seguimiento de evaluación del incremento: Eder (`@KirbyStone69`) asignado a [embeddings #20](https://github.com/ZapataFrame/turing-agent/issues/20), [recuperación #21](https://github.com/ZapataFrame/turing-agent/issues/21) y [conversación/sesiones #24](https://github.com/ZapataFrame/turing-agent/issues/24), con [guía de reproducción](docs/operations/embedding-conversation-handoff.md). El [milestone M4](https://github.com/ZapataFrame/turing-agent/milestone/3) conserva pendientes la evaluación y aceptación. Asignar tareas no acredita que estén realizadas.

## Búsqueda web de respaldo — Tavily implementado localmente

La solicitud del 2026-11-30 queda documentada en [WEB-FALLBACK-01](docs/specifications/web-search-fallback.md) y su [investigación](docs/research/web-search-fallback.md). El usuario eligió Tavily: Search y Extract respaldan faltas de cobertura PDF con citas, privacidad y cancelación, sin modificar el corpus ni trasladar la inferencia. La [decisión 0018](docs/decisions/0018-tavily-web-fallback.md), la [guía](docs/operations/tavily-web-search.md) y el [informe](evaluation/reports/tavily-web-fallback-2026-11-30.md) distinguen implementación y pruebas simuladas. La credencial está configurada solo en el entorno local y un ensayo real acotado confirmó Search/Extract; noticias sin fecha y lugar respaldados se descartan. Cobertura real más amplia, fases detalladas de interfaz y aceptación siguen pendientes; viene deshabilitado por defecto.

## Cómo usar este plan

- Cada tarea tiene un identificador estable para relacionar implementación, decisiones y pruebas. Los milestones se cierran cuando sus tareas obligatorias y criterios de aceptación tienen evidencia.
- Cada milestone comienza con investigación de fundamentos y alternativas, continúa con desarrollo y termina con validación. Investigar y elegir una herramienta no equivale a implementarla o validarla.
- Ollama y LivLiv están confirmados; sus modelos, versiones e integración requieren evaluación. Las demás herramientas mencionadas son candidatas, no decisiones aprobadas.
- Registrar estados como propuesto, investigado, decidido, implementado y validado. Mantener preguntas pendientes visibles; no convertir una propuesta en acuerdo implícito.
- Las rutas de entregables futuros indican dónde se guardarán cuando se realice la tarea; no son archivos existentes ni resultados obtenidos. Usar rutas e identificadores en inglés y documentación en español.
- Al introducir herramientas: fijar versiones, conservar manifiestos y lockfiles aplicables y documentar comandos exactos comprobados en CONTRIBUTING.md. Los modelos, índices y cachés irán en `runtime/` o almacenamiento externo configurable.

### Investigación obligatoria en cada milestone

Antes de implementar, crear `docs/research/mN-<topic>.md` con:

1. Problema concreto, entradas, salidas y papel del proceso dentro del kiosco; explicar sus conceptos fundamentales con un ejemplo que recorra el sistema.
2. Preguntas técnicas y alternativas razonables. Comparar al menos dos cuando existan; si solo hay una viable, justificarlo. Para Ollama y LivLiv, evaluar modos de integración sin sustituir la decisión confirmada.
3. Fuentes primarias consultadas, fecha, versiones y condiciones de licencia. Revisar documentación vigente al ejecutar la investigación.
4. Matriz de calidad, complejidad, consumo de RAM/VRAM, soporte de español y Windows 11, operación local, mantenimiento y licencias; marcar criterios no aplicables y mediciones pendientes.
5. Experimento pequeño reproducible cuando haga falta para decidir, con configuración, resultados y límites. Usar los mismos casos para comparar alternativas y no confundir documentación del proveedor con mediciones propias.
6. Recomendación argumentada y consecuencias. Registrar elecciones en `docs/decisions/` con contexto, alternativas, motivo y consecuencias antes de introducir dependencias permanentes.

El objetivo es elegir la opción que mejor satisfaga los requisitos y la evidencia disponible; no asumir que el framework más complejo produce el mejor resultado. Retirar `.gitkeep` de cada carpeta cuando reciba contenido versionado real.

## M0. Base del proyecto — completado

**Objetivo:** disponer de una base documentada para comenzar el prototipo.

- [x] M0-01 Confirmar kiosco conversacional, LivLiv Player y Ollama.
- [x] M0-02 Registrar la decisión inicial de corpus sintético temporal (antecedente sustituido el 2026-11-18 por fuentes públicas reales; ver decisión 0003).
- [x] M0-03 Crear estructura, reglas Git, README, AGENTS y CONTRIBUTING.
- [x] M0-04 Registrar equipo candidato: Ryzen 7 5800X, 32 GB de RAM, RTX 4060 Ti de 8 GB de VRAM y Windows 11 Pro de 64 bits.
- [x] M0-05 Registrar pantalla MSI G273 a 1920 × 1080 y micrófono de audífonos para pruebas iniciales.
- [x] M0-06 Documentar categorías de consultas y propuesta de operación local para detallarlas en M1.
- [x] M0-07 Registrar dirección del avatar: jaguar personalizado y posibilidad de un personaje temporal existente.
- [x] M0-08 Identificar pendientes y trasladarlos a tareas posteriores: alcance en M1, audio en M6, derechos en M7, equipo e instalación definitivos en M8 y pruebas en sitio en M9.

**Evidencia:** [base del proyecto](docs/operations/project-baseline.md), [decisión inicial del corpus](docs/decisions/0001-synthetic-corpus.md), sustituida por la [política de fuentes públicas de ese momento](docs/decisions/0003-public-knowledge-corpus.md) y documentación del repositorio. El cierre corresponde a la preparación documental solicitada por el usuario; no acredita rendimiento, derechos verificados, aprobación del alcance detallado ni instalación definitiva. La investigación técnica se ejecutará en cada milestone siguiente.

## M1. Alcance, contratos y corpus documental del prototipo

**Depende de:** M0. **Resultado:** conocimiento y comportamientos esperados revisables antes de implementar.

Avance: [respuestas registradas y requisito offline acordado](docs/architecture/m1-scope-and-offline.md); [decisión 0004](docs/decisions/0004-m1-scope-and-tentative-dates.md) para la excepción acotada de fechas. Las aclaraciones del 2026-11-20 excluyen matrículas, permiten correos institucionales públicos sin verificación estudiantil y adoptan estimaciones históricas no confirmadas. Los rangos concretos se elaborarán con fuentes y método; M1-01 quedó integrado por PR #13. M1-02/M1-03/M1-04 quedaron integrados mediante PR #14. La rama local prepara diez documentos, quince entidades, cinco relaciones y veintidós casos. El [contraste de M1](evaluation/reports/m1-local-audit.md) registra verificación técnica y revisión humana pendiente.


Alcance actualizado el 2026-11-27: la [decisión 0015](docs/decisions/0015-prototype-document-corpus.md) admite contenido público, aportado por el usuario y elaborado. La exigencia exclusivamente pública de los avances anteriores deja de bloquear M1. Los lotes 1–7 cuentan con documentos preparados localmente y controles externos de procedencia; la entrega de fuentes ya está integrada; los casos y la revisión del conjunto permanecen pendientes. La entrega documental incorpora 38 fuentes LaTeX y sus manifiestos; su [verificación y consolidación](evaluation/reports/rag-source-consolidation-2026-11-27.md) registra 177 páginas compiladas. M1-05 quedó integrado mediante PR #23 (issue #7 cerrado); las entidades, casos y revisión del conjunto de M1-06–M1-08 permanecen abiertos.

Incremento local del 2026-11-23, aún sin integrar: [piloto de selección de PDFs](evaluation/datasets/pdf-pilot/README.md) para M1-05/M1-07. Se preparan cuatro originales y dieciséis casos de desarrollo/control antes de comparar embeddings, con tres documentos pendientes por OCR/estructura visual y un horario excluido. No sustituye revisión humana ni cierra M1; la comparación M3-R2/M3-06 no se ejecutó en este incremento.

### Investigación y fundamentos

- [x] M1-R1 Explicar documentos, metadatos, procedencia, evidencia, citas y abstención; mostrar cómo una pregunta pasa de una necesidad del visitante a documentos y respuesta esperada.
- [x] M1-R2 Comparar formatos de corpus y casos (por ejemplo, Markdown con metadatos frente a JSON/JSONL) y formatos de contrato (por ejemplo, JSON Schema y OpenAPI); evaluar legibilidad, validación y evolución. Registrar investigación y decisión.

### Tareas

- [x] M1-01 Consolidar las respuestas del usuario: prioridad a estudiantes; primer alcance de carreras/admisión/contacto, enlaces con finalidad y uso, y dirección general del campus. Excluir matrículas por indicación del usuario y conservar la ampliación de servicios como objetivo posterior. Registrar el acceso público a correos institucionales publicados y el uso de estimaciones históricas no confirmadas con método/referencias; sus rangos concretos corresponden a la preparación del corpus, sin presentarlos como fechas oficiales.
- [x] M1-02 Acordar qué funciones deben operar sin Internet, separando preparación, atención y mantenimiento; mantener sin activar proveedores cloud o envíos externos implícitos.
- [x] M1-03 Definir contrato de consulta con identificadores de kiosco, sesión y solicitud, texto, límites de tamaño y validación. Definir respuesta con texto, estado, citas y acciones permitidas como mostrar mapa; especificar errores y expiración.
- [x] M1-04 Definir citas con identificador de documento, versión, fragmento, URL pública original y localización en la fuente; sesiones con inicio, nueva consulta, cierre y cancelación. Precisar si «nueva consulta» conserva contexto o inicia sesión limpia; distinguirla de «terminar sesión» y fijar el comportamiento esperado.
- [x] M1-05 Preparar y versionar el corpus del prototipo con al menos un documento revisado por categoría incluida. Admitir fuentes públicas, aportaciones y contenido elaborado; conservar identidad, versión, hash y origen en un manifiesto externo. Registrar URL, publicador, consulta y vigencia cuando correspondan, sin atribuir las adiciones a la fuente pública. Distinguir documentos preparados, extraídos, revisados e integrados.
- [ ] M1-06 Definir entidades de directorio, procesos y edificios y sus relaciones dentro del escenario documentado. Mantener identificadores estables y coherencia con documentos y mapa; registrar procedencia externa de las partes elaboradas. No inventar contactos atribuidos a personas reales ni recopilar datos privados.
- [ ] M1-07 Crear casos con pregunta, categoría, documentos y fragmentos esperados y comportamiento esperado: respuesta respaldada, falta de evidencia, ambigüedad, contradicción y fuera de alcance. Fijar expectativas contra la versión del corpus, incluido su contenido elaborado. Separar desarrollo y reserva antes de ajustar recuperación o prompts; mantener inyección aislada como prueba técnica.
- [ ] M1-08 Revisar manualmente corpus y casos: identificadores únicos, referencias resolubles, coherencia de fechas, ubicaciones, requisitos y procedimientos, y trazabilidad de origen. Guardar revisión, responsable real y preguntas no resueltas en `evaluation/reports/`, sin atribuir aprobación institucional.

**Entregables previstos:** investigación y decisiones; contratos en `docs/architecture/`; corpus y casos versionados; revisión humana registrada.

**Aceptación:** categorías cubiertas y casos revisados contra una versión fijada del corpus, que puede contener información elaborada; respuestas esperadas presentes en los documentos y abstención cuando falte evidencia. Referencias, hashes y origen trazables, coherencia entre documentos y revisión humana registrada. Integración y verificaciones documentadas sin afirmar operación offline ni aceptación del producto por completar los PDF.

## M2. Entorno reproducible y evaluación de Ollama

**Depende de:** M1 para contratos y casos. **Resultado:** base técnica local que permite comparar modelos sin construir todavía todo el RAG.

### Investigación y fundamentos

- [ ] M2-R1 Explicar inferencia local, tokens, ventana de contexto, cuantización, RAM frente a VRAM, transferencia a CPU y streaming; relacionarlos con la GPU candidata de 8 GB y la ejecución posterior de voz y avatar.
- [ ] M2-R2 Comparar runtimes y frameworks de backend/interfaz (por ejemplo, FastAPI y una alternativa sencilla; Vite con o sin React), modos de ejecución en Windows y clientes de Ollama. Comparar al menos dos configuraciones de modelo/cuantización en Ollama con los mismos casos de español y evidencia proporcionada.

### Tareas

- [ ] M2-01 Inspeccionar el equipo de pruebas disponible y registrar CPU, RAM, GPU, VRAM, Windows, controladores y versiones; distinguirlo del equipo definitivo pendiente de M8.
- [ ] M2-02 Seleccionar y documentar runtimes, framework y herramientas de pruebas; fijar versiones, manifiestos y lockfiles aplicables y crear configuración de ejemplo sin secretos.
- [ ] M2-03 Documentar instalación de Ollama, versión y descarga de cada modelo candidato; registrar identificador exacto o digest, cuantización, licencia y ubicación del almacenamiento.
- [ ] M2-04 Ejecutar un ensayo aislado con evidencia fija y casos M1; medir tiempo de carga, primer token, duración total y memoria para cada configuración. Registrar repeticiones, arranque frío y caliente y errores sin extrapolar al kiosco completo.
- [ ] M2-05 Elegir modelo inicial y parámetros de generación según fidelidad, español y recursos; registrar alternativas descartadas, incertidumbres y presupuesto provisional para voz/avatar.
- [x] M2-06 Crear esqueleto de backend e interfaz con comprobación de salud; interfaz conectada solo al backend y Ollama en una dirección local sin exposición pública directa.
- [x] M2-07 Implementar adaptador de Ollama con límite de espera, errores de servicio no disponible y mecanismo de cancelación; probarlo de forma aislada antes de integrarlo en M4.
- [ ] M2-08 Comprobar desde un entorno limpio los comandos de instalación, configuración y arranque; documentar en CONTRIBUTING.md los que se hayan ejecutado y los prerrequisitos externos.

**Entregables previstos:** investigación, decisiones del stack y modelo, manifiestos, lockfiles, adaptador, informe de comparación y comandos verificados.

**Aceptación:** backend e interfaz arrancan según las instrucciones; se identifica la configuración exacta del modelo y sus límites medidos; caída y timeout de Ollama producen errores controlados. Este hito no acredita RAG ni funcionamiento conjunto con voz/avatar.

## M3. Ingesta e índice de recuperación


Seguimiento creado: [milestone M3](https://github.com/ZapataFrame/turing-agent/milestone/2), [investigación de embeddings #20](https://github.com/ZapataFrame/turing-agent/issues/20) y [evaluación #21](https://github.com/ZapataFrame/turing-agent/issues/21). Incremento local sin integrar: [comparación Qwen3/BGE-M3](evaluation/reports/embedding-pilot-2026-11-23.md) sobre cuatro PDFs y 36 fragmentos Poppler, con tres pasadas. Es evidencia experimental de desarrollo; no acredita comparación del catálogo completo, extracción Docling, reserva independiente ni aceptación de M3. Las tareas conservan sus pendientes.

**Depende de:** M1 y M2. **Resultado:** recuperación reproducible y trazable de evidencia.

### Investigación y fundamentos

- [ ] M3-R1 Explicar normalización, fragmentación, solapamiento, embeddings, similitud, búsqueda léxica, búsqueda vectorial, combinación híbrida y selección de top-k; recorrer un documento hasta un fragmento recuperado.
- [ ] M3-R2 Comparar un índice local sencillo con un servicio como Qdrant; evaluar modelos de embeddings locales para español y variantes de fragmentación. Diseñar comparación de recuperación léxica, vectorial e híbrida antes de adoptar complejidad adicional.

### Tareas

- [x] M3-01 Implementar lector del formato M1 que valide metadatos, tipos e identificadores; rechazar entradas inválidas con diagnóstico que señale archivo y campo.
- [x] M3-02 Normalizar y fragmentar conservando documento, versión y ubicación de origen; generar identificadores estables de fragmento y probar su trazabilidad.
- [x] M3-03 Construir el índice en `runtime/` mediante un comando separado del servicio de conversación; registrar versión de corpus, hashes, embeddings, parámetros y formato del índice.
- [ ] M3-04 Implementar reconstrucción completa y detectar incompatibilidades entre índice, corpus y modelo; comprobar que documentos eliminados o sustituidos no siguen apareciendo tras reindexar.
- [x] M3-05 Implementar recuperación con top-k y parámetros configurables que devuelva fragmentos y metadatos suficientes para validar citas.
- [ ] M3-06 Comparar las variantes de recuperación sobre los mismos casos M1; registrar cobertura de documentos esperados, resultados irrelevantes, latencia y recursos. Seleccionar la opción con evidencia, aunque resulte ser la más simple.
- [ ] M3-07 Añadir casos para corpus vacío, documento corrupto, duplicados, pregunta sin coincidencia y texto con instrucciones incrustadas; mantener todo contenido recuperado como datos.
- [ ] M3-08 Documentar comandos exactos de ingesta, reconstrucción y evaluación y guardar un informe con versiones y límites; probar reconstrucción desde cero.

**Entregables previstos:** módulos en `ingestion/`, configuración de recuperación, pruebas, investigación, decisión e informe de recuperación.

**Aceptación:** reconstruir con los mismos insumos conserva contenido y referencias trazables; ningún fragmento cita documentos inexistentes; comparación reproducible y estrategia elegida documentadas. Los índices permanecen fuera de Git.

## M4. Conversación RAG por texto y sesiones

**Depende de:** M1–M3. **Resultado:** primera consulta completa por texto con evidencia y aislamiento entre visitantes.

### Investigación y fundamentos

- [ ] M4-R1 Explicar construcción del contexto, historial, jerarquía de instrucciones, inyección de prompt, fundamentación, abstención, citas y máquina de estados de una sesión; distinguir recuperación correcta de respuesta fiel.
- [ ] M4-R2 Comparar orquestación directa con librerías de RAG y mecanismos de salida estructurada compatibles con la configuración elegida; evaluar validación, cancelación y trazabilidad antes de agregar dependencias.

### Tareas

- [x] M4-01 Implementar contratos M1 en la API y validar tamaño, tipos, estados e identificadores; rechazar consultas de sesiones cerradas o solicitudes inválidas.
- [x] M4-02 Construir flujo consulta → recuperación → contexto con evidencia → Ollama → validación; separar instrucciones del sistema de documentos y limitar historial/contexto según el modelo.
- [x] M4-03 Versionar prompts para respuesta respaldada, aclaración, abstención y contradicción; incluir información del kiosco como evidencia validada cuando corresponda.
- [x] M4-04 Validar estructura de respuesta y referencias en backend: cada cita debe corresponder a un fragmento recuperado y versión válida; ante salida inválida aplicar una política documentada de reintento acotado o error controlado.
- [x] M4-05 Implementar una sesión activa por kiosco, nueva consulta y cierre según M1; asociar todo trabajo a sesión y solicitud e invalidar resultados tardíos tras su cancelación o reemplazo.
- [x] M4-06 Integrar en una interfaz mínima entrada de texto, estado de espera, respuesta, citas, nueva consulta y detener generación; permitir reintentar tras timeout o caída del modelo.
- [ ] M4-07 Ejecutar casos M1 para fidelidad, abstención, ambigüedad, contradicción y resistencia a instrucciones en documentos; revisar manualmente si las afirmaciones están respaldadas, además de validar los identificadores.
- [ ] M4-08 Probar cerrar sesión durante generación, dos solicitudes consecutivas y llegada tardía de una respuesta; comprobar que la sesión siguiente no recibe contexto ni resultados anteriores y que no se persisten conversaciones por defecto.

**Entregables previstos:** servicio de conversación, prompts, interfaz mínima, pruebas de contratos/sesiones e informe RAG por texto.

**Aceptación:** los casos revisados cumplen el comportamiento esperado y las citas pertenecen a la evidencia recuperada; sin evidencia hay abstención; cancelación y cierre impiden respuestas tardías. Registrar fallos pendientes en lugar de declarar fidelidad total por pasar pruebas de formato.

## M5. Interfaz de kiosco, mapa y ubicación

**Depende de:** M4 y datos de mapa de M1. **Resultado:** consultas visibles y orientación espacial en un mapa de demostración coherente.

### Investigación y fundamentos

- [ ] M5-R1 Explicar estados de interfaz, accesibilidad por teclado, foco, coordenadas de mapa, identificadores de lugares y ubicación fija configurable; distinguir señalar un destino de calcular una ruta.
- [ ] M5-R2 Comparar SVG/imagen con puntos y una biblioteca de mapas con recursos locales; evaluar necesidad real de rutas, soporte offline, licencias y legibilidad en 1920 × 1080. Comparar controles de interacción sin asumir pantalla táctil.

### Tareas

- [x] M5-01 Especificar pantallas y estados: inicio, consulta, espera, respuesta, aclaración, falta de evidencia, error y mapa. Escribir los textos de controles y avisos sobre fuentes, fechas y límites de la información pública.
- [ ] M5-02 Obtener un plano público verificable y versionarlo con edificios/puntos cuyos identificadores coincidan con el corpus; registrar procedencia y condiciones de sus recursos. Si falta plano público, limitar la presentación a ubicaciones respaldadas según el alcance acordado, sin fabricarlo.
- [ ] M5-03 Definir configuración de kiosco con identificador, edificio, punto de mapa y versión; validarla en backend y mostrar ubicación desconocida cuando falte o sea inconsistente.
- [ ] M5-04 Implementar acción tipada de mostrar mapa o señalar destino, validada por backend contra lugares permitidos; impedir que una salida del modelo ejecute instrucciones, HTML o destinos arbitrarios.
- [ ] M5-05 Integrar mapa con respuestas «¿dónde estoy?», «¿en qué edificio estamos?» y búsqueda de destinos; mostrar referencias y no generar recorridos sin datos que los respalden.
- [x] M5-06 Completar navegación por teclado, foco visible, controles legibles y acceso a texto cuando el avatar falle; revisar contraste y desbordamientos en la resolución objetivo.
- [ ] M5-07 Probar lugar inexistente, nombre ambiguo, mapa no disponible, configuración incompleta y cambio de mapa; asegurar mensajes recuperables y vuelta a consulta sin perder controles.

**Entregables previstos:** investigación, especificación de pantallas, interfaz, mapa autorizado, configuración de ubicación y evidencias visuales.

**Aceptación:** la ubicación mostrada coincide con la configuración y el mapa; cada destino válido se señala correctamente; un destino desconocido no se inventa; controles utilizables por teclado y texto disponible ante fallos. Los edificios, puntos y recorridos deben corresponder a evidencia real; una prueba automática no sustituye la comprobación de ubicación y accesibilidad en sitio.

## M6. Voz local: salida TTS y cancelación

**Depende de:** M4; integrar con la interfaz M5. **Resultado:** consulta escrita y respuesta audible.

Aclaración de alcance del usuario el 2026-11-26: no se contempla la opción Hablar. La interfaz retira control, captura y transcripción de micrófono y conserva TTS. Las tareas de entrada por voz que siguen se mantienen como antecedente del plan original y quedan fuera del alcance vigente, sin obligación de implementarlas para cerrar M6; véase la [decisión 0014](docs/decisions/0014-text-input-spoken-output.md). Los requisitos de micrófono de M8/M9 también quedan como antecedentes.

### Investigación y fundamentos

- [ ] M6-R1 Explicar captura, frecuencia de muestreo, canales, detección de voz/silencio, STT, normalización, TTS, reproducción, eco y realimentación; ubicar cada proceso entre entrada y salida del RAG.
- [ ] M6-R2 Comparar al menos dos configuraciones locales de STT y dos de TTS/voz cuando existan alternativas viables (por ejemplo, faster-whisper y otra opción; Piper y otra opción). Comparar español, nombres del corpus, licencia, Windows, latencia y memoria compartida con Ollama.
- [ ] M6-R3 Evaluar pulsar para hablar frente a escucha con detección de voz; considerar ruido, privacidad, activación accidental, accesibilidad y captura de la propia respuesta. Registrar la elección antes de implementar escucha automática.

### Tareas

- [ ] M6-01 Preparar frases de prueba con preguntas de cada categoría, nombres públicos institucionales y edificios documentados; definir evaluación de errores de transcripción e inteligibilidad sin grabar visitantes por defecto.
- [ ] M6-02 Ejecutar comparativa preliminar en el equipo disponible con audífonos; registrar modelo/voz, versiones, licencia, tiempos, errores y consumo. Seleccionar STT/TTS iniciales y fijar sus configuraciones.
- [ ] M6-03 Implementar selección y permiso de micrófono, captura acotada, indicador visible de escucha y fin de captura según el modo elegido; manejar silencio y permiso denegado.
- [ ] M6-04 Integrar STT con transcripción visible y posibilidad de corregir o enviar texto; no enviar una transcripción vacía como consulta al RAG.
- [x] M6-05 Integrar TTS y reproducción en una cola asociada a sesión/solicitud; conservar respuesta escrita y citas. Evitar que el micrófono vuelva a consultar por el audio del kiosco según la estrategia acordada.
- [x] M6-06 Extender detener respuesta y cierre de sesión a captura, STT, generación, TTS, colas y audio; descartar resultados tardíos incluso si un motor no permite detener su cómputo inmediatamente.
- [ ] M6-07 Probar silencio, ruido de prueba, micrófono desconectado, permiso denegado, TTS caído y altavoces no disponibles; permitir continuar por texto con controles utilizables.
- [ ] M6-08 Medir por etapas transcripción, recuperación, generación, síntesis, primera respuesta audible y duración total en configuración conjunta; revisar RAM/VRAM y dejar la prueba acústica definitiva para M9.

**Entregables previstos:** investigación, comparativa de voz, decisiones de captura/STT/TTS, adaptadores, pruebas e informe de tiempos y recursos.

**Aceptación:** consulta hablada completa con texto visible; el modo de captura no provoca consultas repetidas por el propio audio; cancelar corta la reproducción y evita audio tardío en la siguiente sesión. Los fallos de voz permiten seguir por texto; audífonos no acreditan audio en sitio.

## M7. Avatar e integración de LivLiv

**Depende de:** M6 para sincronización con audio; M4 para estados y sesión. **Resultado:** personaje integrado sin acoplarlo al RAG.

### Investigación y fundamentos

- [ ] M7-R1 Explicar adaptador, eventos de conversación, animación, sincronización labial y ciclo de vida del reproductor; identificar cómo se relacionan reproducción de audio, estado visual y cancelación.
- [ ] M7-R2 Revisar documentación vigente de LivLiv y comparar integrar un personaje existente autorizado con preparar el jaguar personalizado; comprobar formato, herramientas de autoría, tiempo de preparación, dependencias, recursos locales y licencias separadas.

### Tareas

- [ ] M7-01 Elegir personaje inicial y registrar derechos de uso/modificación, autoría, atribuciones y restricciones; si el jaguar requiere más trabajo, utilizar un temporal autorizado con la sustitución documentada.
- [ ] M7-02 Fijar versión de LivLiv y documentar instalación, recursos y dependencias externas; comprobar carga local y registrar cualquier requisito de red que afecte a M1.
- [x] M7-03 Implementar adaptador LivLiv separado de conversación y recuperación; mapear los estados de espera, escucha, procesamiento, habla y error a capacidades realmente disponibles.
- [x] M7-04 Sincronizar habla con el audio de M6 y restablecer estado al terminar; vincular eventos a sesión/solicitud y detener animación y audio al cancelar o cerrar.
- [x] M7-05 Mostrar texto y controles si LivLiv no carga, pierde conexión o falla durante una respuesta; permitir recuperación sin reiniciar la sesión del visitante.
- [ ] M7-06 Ejecutar consulta completa con avatar, STT, TTS y Ollama; medir recursos conjuntos y desfase observado. Probar interrupción durante el habla y recarga del reproductor.
- [ ] M7-07 Documentar contrato del adaptador y procedimiento para sustituir el temporal por el jaguar; mantener pendiente la aceptación visual del diseño personalizado si todavía no existe.

**Entregables previstos:** investigación, decisión del personaje, inventario de licencias/atribuciones en `assets/avatars/`, adaptador e informe de integración.

**Aceptación:** personaje inicial autorizado, habla y cancelación coordinadas y fallo del avatar sin bloquear texto/controles. Un avatar temporal puede cerrar la integración; la creación y aceptación del jaguar siguen pendientes si no se han entregado.

## M8. Instalación y operación del kiosco

**Depende de:** M5–M7. **Resultado:** equipo instalable y recuperable con controles de operación separados.

### Investigación y fundamentos

- [ ] M8-R1 Explicar arranque y dependencias de servicios, direcciones de escucha, comprobación de salud, reinicio, timeouts, limpieza de sesión, retención y recuperación ante fallos; distinguir funcionamiento local de offline verificado.
- [ ] M8-R2 Comparar opciones de arranque/supervisión y modo kiosco en Windows 11 Pro; evaluar mantenimiento, permisos mínimos y recuperación. Comparar alternativas de micrófono, altavoces y montaje disponibles mediante una prueba preliminar antes de decidir instalación.

### Tareas

- [ ] M8-01 Confirmar PC definitiva, resolución, montaje, altura, distancia de uso y controles; elegir micrófono y altavoces y registrar diferencias frente al equipo candidato y los audífonos.
- [ ] M8-02 Configurar ubicación física del kiosco y mapa correspondiente; distinguir configuración de instalación, información pública recuperable y entornos de evaluación sin inventar hechos universitarios.
- [x] M8-03 Implementar reinicio por inactividad configurable con aviso y extensión cuando corresponda; al cerrar limpiar historial, texto, mapa temporal y colas de audio, invalidando el trabajo previo.
- [x] M8-04 Configurar arranque ordenado de inferencia, backend e interfaz, estado de salud y reinicio ante caída; mostrar al visitante un estado recuperable si un servicio aún no está listo.
- [x] M8-05 Separar funciones de visitante y administración; restringir servicios de inferencia al acceso local necesario y validar que el frontend solo use el backend.
- [x] M8-06 Documentar qué datos existen en memoria, archivos y logs, sus plazos y limpieza; desactivar persistencia de audio/conversaciones por defecto y excluir contenido sensible de diagnósticos.
- [x] M8-07 Preparar procedimiento de instalación, actualización y reversión con versiones y configuración; separar preparación de modelos/recursos del arranque cotidiano.
- [ ] M8-08 Probar reinicio del equipo, caída individual de servicios, falta de modelo/índice y cierre durante respuesta; comprobar recuperación o diagnóstico claro sin recuperar conversaciones de visitantes anteriores.

**Entregables previstos:** investigación, configuración de instalación, scripts en `deploy/` o `scripts/`, procedimientos en `docs/operations/` y registro del equipo definitivo.

**Aceptación:** arranque y recuperación comprobados en Windows objetivo; una sesión nueva no ve ni envía datos anteriores; administración separada y retención documentada. Instalación pendiente de validación acústica y de uso en M9.

## M9. Evaluación integral y aceptación del prototipo

**Depende de:** M1–M8. **Resultado:** evidencia reproducible de lo que funciona y registro de límites y aceptación humana.

### Investigación y fundamentos

- [ ] M9-R1 Explicar evaluación de recuperación frente a fidelidad, errores de transcripción, inteligibilidad, latencia por etapas, arranque frío/caliente y pruebas de usabilidad; distinguir pruebas técnicas de fidelidad a fuentes, vigencia institucional y aceptación humana.
- [ ] M9-R2 Comparar evaluación manual estructurada con herramientas automatizadas, incluyendo Ragas solo si aporta valor y se puede configurar sin envíos externos implícitos. Elegir instrumentos para tiempos, recursos y observación de conexiones sin conservar conversaciones.

### Tareas

- [ ] M9-01 Congelar una versión de corpus, casos, modelos, prompts, índice y configuración; definir protocolo, repeticiones, instrumentos y umbrales de aceptación para revisión del usuario antes de evaluar.
- [ ] M9-02 Comprobar que los casos reservados en M1 no se usaron para ajustar prompts o recuperación y ejecutar con ellos la evaluación de texto, citas, abstención, ambigüedad, contradicción, inyección y mapa; informar resultados por categoría y fallos concretos.
- [ ] M9-03 Medir consulta hablada completa con avatar, tiempos por etapa, primera respuesta audible, duración total y memoria; separar arranque frío/caliente y describir variabilidad sin prometer tiempos no medidos.
- [ ] M9-04 Probar en el lugar de instalación con equipo definitivo en un momento tranquilo y otro de mayor ruido; registrar distancia, condiciones, errores al entender preguntas e inteligibilidad para participantes.
- [ ] M9-05 Revisar en pantalla real legibilidad, teclado y controles disponibles, transcripción, citas, mapa y avisos; comprobar que una persona puede completar y terminar una consulta sin ayuda técnica.
- [ ] M9-06 Ejecutar matriz de fallos: micrófono/altavoz/servicio no disponible, índice inválido, falta de evidencia, cancelación, inactividad y respuesta tardía; confirmar recuperación y separación entre visitantes.
- [ ] M9-07 Si el alcance M1 exige offline, arrancar sin Internet y ejecutar texto, voz, mapa y avatar; observar intentos de conexión y documentar dependencias externas. Si no se acordó, registrar ese límite sin afirmar operación completamente offline.
- [ ] M9-08 Corregir fallos respecto de los criterios acordados y repetir las pruebas afectadas; conservar informe final con versiones, comandos reales, resultados, límites y pendientes.
- [ ] M9-09 Solicitar revisión humana del prototipo y registrar aceptación, aceptación con pendientes o rechazo, con responsable y observaciones; no inferirla de pruebas automatizadas ni presentarla como aprobación institucional.

**Entregables previstos:** protocolo, conjunto reservado de evaluación, informes en `evaluation/reports/`, matriz de fallos y registro de revisión humana.

**Aceptación:** criterios acordados evaluados con evidencia trazable y resultados reproducibles; pendientes explícitos; revisión humana registrada. Si no se cumplen los criterios, el milestone permanece abierto aunque exista un informe.

## M10. Evoluciones condicionales

**Activación:** solo cuando se solicite la evolución correspondiente; no bloquea la aceptación del prototipo con fuentes públicas. La incorporación inicial de fuentes públicas ya forma parte de M1, no es una evolución opcional.

### Investigación y fundamentos

- [ ] M10-R1 Para ampliar fuentes públicas, explicar vigencia, revisión editorial, datos personales y migración de índices, reutilizando la política ya definida en M1. Para el jaguar definitivo, explicar preparación de recursos y sustitución mediante el adaptador.
- [ ] M10-R2 Investigar nuevas fuentes públicas y formatos adicionales a los incorporados en M1, y alternativas de autoría/exportación compatibles con LivLiv para el jaguar; registrar viabilidad, derechos y decisiones antes de ejecutar cada evolución.

### Tareas

- [ ] M10-01 Si se solicita ampliar el corpus público, inventariar las nuevas fuentes, responsables, condiciones, vigencia y política de actualización; conservar la exclusión de información privada.
- [ ] M10-02 Preparar las nuevas versiones de documentos públicos con procedencia verificable y revisión humana; conservar historial y separar resultados de evaluación por versión de corpus.
- [ ] M10-03 Reconstruir el índice de fuentes públicas, ejecutar un conjunto nuevo de evaluación y comprobar retirada de fuentes caducadas; habilitar reversión al entorno previo.
- [ ] M10-04 Si se utilizó avatar temporal, producir e incorporar el jaguar personalizado con derechos y atribuciones registrados; repetir sincronización, cancelación, recursos y revisión visual humana.
- [ ] M10-05 Actualizar alcance, informes y revisión humana según el cambio; incorporar nuevas funciones solo mediante investigación, tareas y criterios específicos.

**Aceptación:** cada evolución activada tiene sus propios permisos, evidencia y aceptación; ni la publicación de una fuente ni una prueba automática acreditan por sí solas la vigencia completa o aceptación institucional del sistema. Los elementos no solicitados se mantienen condicionales.

## Próxima actividad

Verificar cobertura, vigencia y citas con el catálogo PDF operativo, conforme a la [decisión 0012](docs/decisions/0012-local-pdf-rag.md). Continuar M1-05–M1-08 con los pendientes del [corpus de demostración](evaluation/reports/m1-local-audit.md). Validar el arranque, la consulta, la voz y el avatar en el equipo de instalación antes de cerrar M8–M9.
