# M1 — Cuestionario de alcance y operación

Fecha: 2026-11-18. Estado: propuesta para evaluación del usuario; respuestas pendientes. Este documento ayuda a resolver [M1-01, issue #3](https://github.com/ZapataFrame/turing-agent/issues/3) y [M1-02, issue #4](https://github.com/ZapataFrame/turing-agent/issues/4). No cierra ninguna issue ni acredita funcionamiento del prototipo.

## Instrucciones y límites ya acordados

Elegir A, B o C en cada pregunta, o escribir una respuesta libre que precise o sustituya las opciones. La opción A es la recomendada; no se considera aprobada hasta recibir una respuesta explícita. Se pueden añadir condiciones a cualquier elección.

Por instrucción del usuario, el conocimiento universitario procederá únicamente de información pública real y verificable. Esto ya es una regla del proyecto, no una pregunta de este cuestionario. Las fuentes iniciales indicadas son el [sitio institucional](https://www.upvictoria.edu.mx/), [SIISU](https://siisu.upvictoria.edu.mx/) y [Eclass](https://eclass.upvictoria.edu.mx/), además de otros documentos públicos cuya procedencia se pueda comprobar.

No se usarán credenciales, expedientes, calificaciones, datos privados ni contenido tras inicio de sesión. No se inventarán personas, edificios, mapas, requisitos o respuestas para cubrir información ausente. La presencia de un documento en Internet tampoco acredita por sí sola su vigencia. Los datos que falten o no puedan verificarse quedarán pendientes.

## Preguntas

### 1. Público principal — M1-01 / #3

¿A quién atenderá principalmente el primer prototipo?

- **A. Aspirantes, estudiantes y visitantes — Recomendada.** Permite cubrir las consultas iniciales desde información pública.
- B. Principalmente aspirantes y sus familias.
- C. Principalmente estudiantes actuales.

**Respuesta elegida o libre:** [PENDIENTE]

### 2. Categorías iniciales — M1-01 / #3

¿Qué alcance tendrá la primera versión, utilizando únicamente fuentes públicas verificables?

- **A. Carreras, admisión, trámites, servicios, contactos y orientación por el campus — Recomendada.** Incluir cada categoría solo cuando exista evidencia suficiente.
- B. Solo carreras, admisión y contacto institucional.
- C. Todas las categorías públicas disponibles desde el inicio.

**Respuesta elegida o libre:** [PENDIENTE]

### 3. Trámites y plataformas — M1-01 / #3

¿Cómo debe ayudar con trámites y plataformas como SIISU o Eclass?

- **A. Explicar procedimientos públicos y enlazar al sitio; sin iniciar sesión ni ejecutar trámites — Recomendada.** Mantiene el primer alcance como orientación informativa.
- B. Solo indicar el enlace y el área responsable.
- C. Añadir instrucciones detalladas cuando existan manuales públicos verificables.

Ninguna opción permite acceder a cuentas o consultar información privada. Elegir C exige comprobar que cada paso descrito está publicado y sigue vigente.

**Respuesta elegida o libre:** [PENDIENTE]

### 4. Profesores y personal — M1-01 / #3

¿Qué información de profesores y personal incluir?

- **A. Nombre, cargo, área y contacto institucional publicados oficialmente — Recomendada.** Limita la ficha a información institucional verificable.
- B. Solo directorio de áreas, sin fichas de personas.
- C. También perfiles académicos públicos respaldados por fuentes verificadas.

En todas las opciones se excluyen datos personales privados y expedientes. No se deducirán horarios, ubicaciones o contactos ausentes de las fuentes.

**Respuesta elegida o libre:** [PENDIENTE]

### 5. Significado de «matrículas» — M1-01 / #3

Cuando se menciona «matrículas», ¿a qué consultas se hace referencia?

- **A. Orientación pública sobre inscripción y cómo obtener o recuperar la matrícula — Recomendada.** Explica el procedimiento publicado sin consultar el identificador de una persona.
- B. Cifras públicas de estudiantes inscritos, con fecha y fuente.
- C. Ambas: procedimientos y estadísticas públicas.

**Respuesta elegida o libre:** [PENDIENTE]

### 6. Mapa y ubicación del kiosco — M1-01 / #3

¿Cómo tratar el mapa y la ubicación del kiosco si no se encuentra un plano público verificable?

- **A. Mostrar solo ubicaciones respaldadas; esperar el plano y la ubicación exacta del kiosco — Recomendada.** No completar edificios o recorridos con supuestos.
- B. Empezar con dirección general del campus y enlaces públicos de ubicación.
- C. Dejar el mapa fuera de la primera versión.

La ubicación exacta del kiosco requiere confirmar su instalación. Ninguna opción supone GPS o seguimiento del visitante, ni autoriza inventar un plano. Un enlace de ubicación general no equivale a un mapa interior del campus.

**Respuesta elegida o libre:** [PENDIENTE]

### 7. Operación sin Internet — M1-02 / #4

¿La atención debe funcionar sin Internet después de preparar los recursos locales?

- **A. Sí: texto, voz, documentos descargados, mapa disponible y avatar locales; conexión para actualizar — Recomendada.** Los enlaces externos necesitarán conexión para abrirse, aunque el kiosco pueda mostrar sus referencias.
- B. Puede necesitar Internet durante la atención para consultar fuentes públicas.
- C. Texto local al inicio; evaluar después voz, mapa y avatar sin Internet.

La elección define el requisito a investigar y validar; no acredita que los componentes ya funcionen offline. Ninguna opción habilita proveedores cloud o envíos externos implícitos.

**Respuesta elegida o libre:** [PENDIENTE]

### 8. Actualización y vigencia — M1-01 y M1-02 / #3 y #4

¿Cómo actualizar y comprobar la vigencia de fechas, requisitos y convocatorias?

- **A. Actualizaciones manuales revisadas; fecha y vigencia visibles; no presentar documentos antiguos como actuales — Recomendada.** Permite comenzar con un proceso controlado y auditable.
- B. Comprobaciones automáticas semanales y revisión antes de publicar cambios.
- C. Comprobaciones automáticas diarias y revisión antes de publicar cambios.

La frecuencia de comprobación no garantiza que la institución publique información nueva. Si no hay una fuente vigente, el asistente debe indicar ese límite. Las opciones B y C requerirán investigación y tareas concretas de actualización, sin presuponer que ese mecanismo exista.

**Respuesta elegida o libre:** [PENDIENTE]

## Registro y tareas posteriores

| Decisión | Preguntas | Issue y resultado pendiente |
| --- | --- | --- |
| Audiencia, categorías y límites del servicio | 1–6 | #3: registrar las respuestas y una tabla de incluidos, excluidos y pendientes. |
| Requisito local y dependencias de red | 7 | #4: separar preparación, atención y mantenimiento, con excepciones explícitas. |
| Política de actualización y vigencia | 8 | #3 y #4: acordar responsable y mecanismo; detallar implementación y validación en sus etapas. |

Después de recibir las respuestas: concretar contratos y referencias en M1-03/M1-04, seleccionar documentos públicos en M1-05, verificar entidades y relaciones reales en M1-06 y preparar casos respaldados por esas fuentes en M1-07. M1-08 conserva la revisión humana de coherencia y evidencia. Los acuerdos de este cuestionario tampoco acreditan implementación o aceptación del producto.

La investigación de tecnologías y fundamentos de cada proceso seguirá siendo obligatoria antes de implementarlo, según el ROADMAP y CONTRIBUTING.
