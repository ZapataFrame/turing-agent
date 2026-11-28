# Recuperación académica y seguimientos por carrera

## Corrección

Las consultas de duración, asignaturas de un cuatrimestre y cuatrimestres de estadía identifican la carrera mediante un vocabulario de nombres y abreviaturas. Ese vocabulario no contiene respuestas. El adaptador lee en una instantánea los fragmentos ordenados de las fichas o planes activos correspondientes a la carrera y conserva sus localizadores originales.

La duración se extrae del campo explícito de la ficha. Las asignaturas y estadías se extraen de las filas del plan, delimitadas por los encabezados de cuatrimestre. Se omiten subtotales y columnas repetidas. Cada afirmación conserva las citas de las filas que la respaldan. Si falta la carrera se pide aclaración; si falta evidencia o hay varias versiones que no permiten una selección única, se abstiene. La extracción no añade asignaturas, fechas ni duraciones por inferencia y no mezcla carreras.

El seguimiento conserva el tema de la pregunta del usuario aunque no se haya logrado responder. Solo se recupera la carrera de la pregunta temática inmediatamente anterior; un cambio explícito de tema impide arrastrarla. Las sesiones guardan la pregunta resuelta como contexto, sin convertir una no-respuesta en un hecho confirmado. Los reinicios siguen limpiando el historial.

El lector general también colapsa celdas combinadas cuyo valor aparece repetido bajo todas las columnas y elimina frases duplicadas de un mismo documento. Los originales y la extracción guardada no se modifican.

## Verificación

- 112 pruebas unitarias aprobadas, incluyendo datos de carreras distintas, cifras de duración deliberadamente diferentes de las del corpus real, seguimientos tras una no-respuesta, cambio de tema, documento retirado y filas duplicadas.
- 28 pruebas de integración aprobadas. Se actualizaron expectativas antiguas que todavía exigían el aviso genérico de vigencia y respuestas web prefijadas, retirados por solicitud del usuario.
- Reproducción en el catálogo real y después mediante HTTP contra el kiosco reiniciado: duración de Mecatrónica, materias de primer cuatrimestre, estadías y duración por la abreviatura ITI. Las cuatro respuestas resultaron respaldadas y con citas `synthetic_demo`, sin subtotales ni texto de tabla repetido.
- Resultado local detallado en `runtime/academic-api-check-2026-11-28.json`. No se guardaron conversaciones de visitantes; las preguntas son el banco técnico explícito de esta corrección.
- `git diff --check` correcto. No se introducen dependencias.

## Límites y estado

La lectura estructurada cubre esos tres tipos de consulta en las seis carreras identificadas cuando el PDF conserva los campos y encabezados esperados. El resto de consultas mantiene la recuperación y selección general existentes. Esto no implementa un corrector ortográfico ni resuelve la indisponibilidad observada de embeddings. Los casos corregidos no necesitan generar hechos con el LLM: leen información explícita del PDF.

El kiosco local se reinició y la comprobación HTTP terminó su sesión. Cambios locales, sin commit ni publicación durante este incremento.
