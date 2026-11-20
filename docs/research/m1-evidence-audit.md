# M1-08 — Auditoría técnica de la evidencia inicial

Fecha: 2026-11-20. Estado: revisión técnica independiente con agente; **no aprobación humana o institucional**. No se promovió ningún registro `review_pending`, no se ejecutó RAG y no se modificaron documentos, entidades o casos de evaluación.

## Alcance y método

Se revisaron las cuatro versiones `1.0.0` heredadas del corpus, sus ocho entidades y los doce casos de desarrollo/reserva. Se contrastaron los resúmenes con las capturas locales referidas y, cuando la herramienta web pudo abrirlos, con los originales públicos. Los cuatro SHA-256 locales coincidieron con sus metadatos. No se usaron credenciales, cuentas o mecanismos para superar restricciones; no se desactivó TLS.

La revisión de la partición reservada se limitó a consistencia documental. No se modificó esa partición ni se utilizó para ajustar recuperación, prompts o comportamiento de un modelo. La correspondencia de un hash comprueba bytes locales; no demuestra actualidad, fidelidad semántica o aceptación.

## Resultado por documento

| Documento y versión | Evidencia contrastada | Resultado y límite |
| --- | --- | --- |
| `sic-upv-location-contact` / `1.0.0` | [Original público SIC](https://sic.gob.mx/ficha.php?disciplina=&table=universidad&table_id=3497), sección de ficha y última modificación; captura HTML local | Dirección general y contactos institucionales del resumen corresponden a la ficha. La actualización declarada de 2025 se conserva separada de publicación desconocida. El enlace de Google Maps de la entidad coincide con el `href` capturado; no acredita ubicación interior del kiosco. No se verificó vigencia actual por una segunda fuente reciente. |
| `tamaulipas-upv-programs-2025` / `1.0.0` | [Boletín UPV-026-2025](https://tamaulipas.gob.mx/2025/09/consolidara-upv-liderazgo-academico-en-ciclo-escolar-2025-2026/), fecha y párrafo de programas; HTML local | Los seis programas del resumen y las entidades corresponden a la publicación. Se atribuyen al ciclo histórico correcto, sin asegurar admisión vigente en noviembre de 2026. |
| `tamaulipas-upv-admission-2025` / `1.0.0` | [Boletín UPV-017-2025](https://tamaulipas.gob.mx/2025/05/realiza-upv-examen-de-admision-a-aspirantes-de-nuevo-ingreso/), fecha y cuerpo leídos con herramienta web; resumen local identificado | Organización del proceso y participación de las instituciones mencionadas están respaldadas. La fecha de publicación no se convierte en fecha exacta del examen. La captura local es un resumen propio, no HTML del servidor; su hash no permite reconstruir el cuerpo original. |
| `upv-eclass-public-home` / `1.0.0` | Captura HTML local: bienvenida, navegación y pie de contacto; relectura web actual agotó tiempo de espera | Propósito, controles visibles y correo institucional están presentes en la captura. No se encontró en ella una fecha de actualización que justifique declarar vigencia actual. No se probó acceso al interior de cursos, funcionamiento de cuentas o ejecución de los controles; la portada pública no lo acredita. |

Los tres originales leídos con herramienta web se consultaron el 2026-11-20. No se presenta el timeout de Eclass como prueba de que el sitio esté caído para otros usuarios.

## Entidades, referencias y cobertura

Las referencias de las ocho entidades corresponden a documentos y versiones presentes. Se conservan como ubicación general, plataforma y programas históricos; no se añadieron personas, cargos, correos personales, edificios o rutas no documentados. Los contactos seleccionados tienen función institucional explícita en la evidencia revisada. La ficha SIC contiene además un correo de persona, pero no se incorporó al directorio sin contexto suficiente de función/carrera.

Los doce casos tienen referencias existentes o ausencia de evidencia expresamente esperada. Los casos de calendario actual y ubicación interior no exigen fabricar una respuesta. La falta de contradicción real documentada se conserva como límite de cobertura, en vez de alterar el corpus para crear una. No hay prueba de respuestas del modelo: se auditaron datos y criterios esperados.

La cobertura inicial sigue siendo parcial: falta oferta/admisión vigente, directorio del personal solicitado y lectura pública suficiente de SIISU. No se auditó un plano interior ni una fuente que permita calcular ventanas futuras de inscripción. Esta revisión no acredita completar M1-05–M1-08.

## Hallazgo accionable

**P2 — El caso de programas puede aceptar una respuesta que omite los programas.** En `evaluation/datasets/public/development.jsonl`, caso `dev-programs-historical` (línea 4 al revisar), la pregunta solicita cuáles programas se anunciaban, pero `required_facts` solo exige presentar la relación como histórica. Ese criterio temporal es necesario, pero no especifica que la respuesta incluya la relación respaldada. Una respuesta que únicamente diga que se trata de una oferta de 2025–2026 podría satisfacer la rúbrica sin contestar lo solicitado.

Recomendación: incorporar al criterio del caso de desarrollo la relación de programas respaldada por el documento o los identificadores/nombres de las seis entidades, conservando el periodo histórico y la prohibición de atribuir vigencia actual. Es una mejora de la precisión de la evaluación, no una modificación de los hechos ni del conjunto reservado. No se realizó aquí el cambio.

## Pendientes de revisión

Registrar la decisión humana sobre fidelidad y vigencia antes de activar cada versión; corregir la precisión de la rúbrica indicada; completar las fuentes faltantes y conservar la distinción entre HTML original y resumen de herramienta. Si una fuente o resumen cambia, revisar la versión y las referencias afectadas. La futura evaluación de RAG deberá medir recuperación y respuesta separadamente, con la reserva sin uso para ajustes.
