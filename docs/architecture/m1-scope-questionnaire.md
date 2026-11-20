# M1 — Cuestionario de alcance y operación

Fecha inicial: 2026-11-18; aclaraciones recibidas el 2026-11-20. Estado: ocho respuestas registradas; matrículas excluida, correos públicos sin restricción estudiantil y estimaciones históricas aceptadas. El procedimiento técnico inicial de mantenimiento manual por versión se propone en la siguiente entrega, sin atribuirlo a una selección del usuario. Requisitos documentados, sin implementación. Este documento ayuda a resolver [M1-01, issue #3](https://github.com/ZapataFrame/turing-agent/issues/3) y [M1-02, issue #4](https://github.com/ZapataFrame/turing-agent/issues/4). No cierra ninguna issue ni acredita funcionamiento del prototipo.

## Instrucciones y límites ya acordados

Elegir A, B o C en cada pregunta, o escribir una respuesta libre que precise o sustituya las opciones. La opción A es la recomendada; no se considera aprobada hasta recibir una respuesta explícita. Se pueden añadir condiciones a cualquier elección.

Por instrucción del usuario, el conocimiento real de la universidad procederá de información pública verificable. La aclaración del 2026-11-20 permite estimaciones históricas no confirmadas, documentadas en la decisión 0004; no cambia el origen real del resto del corpus. Las fuentes iniciales indicadas son el [sitio institucional](https://www.upvictoria.edu.mx/), [SIISU](https://siisu.upvictoria.edu.mx/) y [Eclass](https://eclass.upvictoria.edu.mx/), además de otros documentos públicos cuya procedencia se pueda comprobar.

No se usarán credenciales, expedientes, calificaciones, datos privados ni contenido tras inicio de sesión. No se inventarán personas, edificios, mapas, requisitos o respuestas para cubrir información ausente. La presencia de un documento en Internet tampoco acredita por sí sola su vigencia. Los datos que falten o no puedan verificarse quedarán pendientes.

## Preguntas

### 1. Público principal — M1-01 / #3

¿A quién atenderá principalmente el primer prototipo?

- **A. Aspirantes, estudiantes y visitantes — Recomendada.** Permite cubrir las consultas iniciales desde información pública.
- B. Principalmente aspirantes y sus familias.
- C. Principalmente estudiantes actuales.

**Respuesta registrada:** A con precisión: aspirantes, estudiantes y visitantes, con orientación prioritaria a estudiantes.

### 2. Categorías iniciales — M1-01 / #3

¿Qué alcance tendrá la primera versión, utilizando únicamente fuentes públicas verificables?

- **A. Carreras, admisión, trámites, servicios, contactos y orientación por el campus — Recomendada.** Incluir cada categoría solo cuando exista evidencia suficiente.
- B. Solo carreras, admisión y contacto institucional.
- C. Todas las categorías públicas disponibles desde el inicio.

**Respuesta registrada:** B para el primer alcance con fuentes públicas: carreras, admisión y contacto institucional. El objetivo posterior es A, ampliado con más funciones cuando se disponga de evidencia suficiente; no se considera satisfecha esa ampliación por inventar contenido.

### 3. Trámites y plataformas — M1-01 / #3

¿Cómo debe ayudar con trámites y plataformas como SIISU o Eclass?

- **A. Explicar procedimientos públicos y enlazar al sitio; sin iniciar sesión ni ejecutar trámites — Recomendada.** Mantiene el primer alcance como orientación informativa.
- B. Solo indicar el enlace y el área responsable.
- C. Añadir instrucciones detalladas cuando existan manuales públicos verificables.

Ninguna opción permite acceder a cuentas o consultar información privada. Elegir C exige comprobar que cada paso descrito está publicado y sigue vigente.

**Respuesta registrada:** Respuesta libre: indicar el enlace, para qué sirve y cómo se usa. La explicación de uso debe estar respaldada por contenido público; no implica iniciar sesión ni realizar trámites por el visitante.

### 4. Profesores y personal — M1-01 / #3

¿Qué información de profesores y personal incluir?

- **A. Nombre, cargo, área y contacto institucional publicados oficialmente — Recomendada.** Limita la ficha a información institucional verificable.
- B. Solo directorio de áreas, sin fichas de personas.
- C. También perfiles académicos públicos respaldados por fuentes verificadas.

En todas las opciones se excluyen datos personales privados y expedientes. No se deducirán horarios, ubicaciones o contactos ausentes de las fuentes.

**Respuesta registrada:** Respuesta libre: nombres, cargo, carrera y correo; «esto de correo solo valido para estudiantes». Aclaración del 2026-11-20: incluir nombre, cargo, carrera y correo institucional cuando estén públicamente publicados. El acceso a esos contactos es público; no se requiere verificar que el visitante sea estudiante.

### 5. Significado de «matrículas» — M1-01 / #3

Cuando se menciona «matrículas», ¿a qué consultas se hace referencia?

- **A. Orientación pública sobre inscripción y cómo obtener o recuperar la matrícula — Recomendada.** Explica el procedimiento publicado sin consultar el identificador de una persona.
- B. Cifras públicas de estudiantes inscritos, con fecha y fuente.
- C. Ambas: procedimientos y estadísticas públicas.

**Respuesta registrada:** El usuario no identifica a qué se refiere «matrícula». Aclaración: puede significar número de estudiante o inscripción. Aclaración del 2026-11-20: «No hace falta lo de matriculas». Categoría excluida del alcance; no se consulta ni recopila matrícula individual.

### 6. Mapa y ubicación del kiosco — M1-01 / #3

¿Cómo tratar el mapa y la ubicación del kiosco si no se encuentra un plano público verificable?

- **A. Mostrar solo ubicaciones respaldadas; esperar el plano y la ubicación exacta del kiosco — Recomendada.** No completar edificios o recorridos con supuestos.
- B. Empezar con dirección general del campus y enlaces públicos de ubicación.
- C. Dejar el mapa fuera de la primera versión.

La ubicación exacta del kiosco requiere confirmar su instalación. Ninguna opción supone GPS o seguimiento del visitante, ni autoriza inventar un plano. Un enlace de ubicación general no equivale a un mapa interior del campus.

**Respuesta registrada:** B: empezar con dirección general del campus y enlaces públicos de ubicación. No inventar plano interno, edificios o ubicación exacta del kiosco.

### 7. Operación sin Internet — M1-02 / #4

¿La atención debe funcionar sin Internet después de preparar los recursos locales?

- **A. Sí: texto, voz, documentos descargados, mapa disponible y avatar locales; conexión para actualizar — Recomendada.** Los enlaces externos necesitarán conexión para abrirse, aunque el kiosco pueda mostrar sus referencias.
- B. Puede necesitar Internet durante la atención para consultar fuentes públicas.
- C. Texto local al inicio; evaluar después voz, mapa y avatar sin Internet.

La elección define el requisito a investigar y validar; no acredita que los componentes ya funcionen offline. Ninguna opción habilita proveedores cloud o envíos externos implícitos.

**Respuesta registrada:** A: texto, voz, documentos descargados, mapa disponible y avatar locales tras preparación; conexión para actualizar. Abrir enlaces externos requiere conexión. Es un requisito acordado, todavía sin validación técnica.

### 8. Actualización y vigencia — M1-01 y M1-02 / #3 y #4

¿Cómo actualizar y comprobar la vigencia de fechas, requisitos y convocatorias?

- **A. Actualizaciones manuales revisadas; fecha y vigencia visibles; no presentar documentos antiguos como actuales — Recomendada.** Permite comenzar con un proceso controlado y auditable.
- B. Comprobaciones automáticas semanales y revisión antes de publicar cambios.
- C. Comprobaciones automáticas diarias y revisión antes de publicar cambios.

La frecuencia de comprobación no garantiza que la institución publique información nueva. Si no hay una fuente vigente, el asistente debe indicar ese límite. Las opciones B y C requerirán investigación y tareas concretas de actualización, sin presuponer que ese mecanismo exista.

**Respuesta registrada:** Respuesta libre: «Esto sera con datos falsos inventados, podemos poner rango de fechas fijas donde tentativamente se abren inscripciones en base a datos anteriores». Aclaración del 2026-11-20: se eligen estimaciones basadas en antecedentes públicos, etiquetadas como tentativas/no confirmadas; no fechas ficticias de demostración. Los intervalos concretos se elaborarán tras verificar las fuentes históricas y el método, sin presentarlos como calendario oficial ni inventar otras categorías. La frecuencia, responsable y mecanismo de actualización de fuentes reales no fueron elegidos con esta respuesta.

## Registro y tareas posteriores

Los acuerdos consolidados y los pendientes están en [alcance y operación](m1-scope-and-offline.md). La [decisión 0004](../decisions/0004-m1-scope-and-tentative-dates.md) registra la excepción acotada de fechas tentativas; no vuelve ficticio el corpus público y recoge las aclaraciones confirmadas el 2026-11-20.

| Decisión | Preguntas | Issue y resultado pendiente |
| --- | --- | --- |
| Audiencia, categorías y límites del servicio | 1–6 | #3: respuestas registradas; tabla consolidada en alcance y operación; aclaraciones de correos/estimaciones resueltas y matrículas excluida; entrega pendiente de integración. |
| Requisito local y dependencias de red | 7 | #4: requisito offline acordado y fases separadas; mantenimiento manual por versión propuesto, sin activación automática. |
| Política de actualización y vigencia | 8 | #3 y #4: no se eligió frecuencia/responsable/mecanismo; se aceptaron estimaciones históricas; los rangos concretos requieren preparación y revisión. |

Con las respuestas ya registradas, avanzar sobre las categorías acordadas: concretar contratos y referencias en M1-03/M1-04, seleccionar documentos públicos en M1-05, verificar entidades y relaciones reales en M1-06 y preparar casos respaldados por esas fuentes en M1-07. M1-08 conserva la revisión humana de coherencia y evidencia. Los acuerdos de este cuestionario tampoco acreditan implementación o aceptación del producto.

La investigación de tecnologías y fundamentos de cada proceso seguirá siendo obligatoria antes de implementarlo, según el ROADMAP y CONTRIBUTING.
