# Piloto UPV de fragmentación de PDF con BM25

**Versión 0.1 · 21 de noviembre de 2026 · Plan para revisión.** Ingeniería prepara los datos y ejecuta las dos variantes. Una persona revisora coteja las referencias con los originales y resuelve discrepancias antes del ensayo. El responsable del proyecto decide la estrategia al leer los resultados pareados. Son roles propuestos, con asignación pendiente.

## Pregunta y alcance

¿Conserva mejor el corte por estructura la evidencia completa de una pregunta que una ventana fija, dentro del mismo presupuesto de lectura? El visitante necesita distinguir trámites, periodos, destinatarios y columnas de una misma página. El piloto evalúa recuperación local. La salida evaluada son los dos pasajes recuperados y sus citas. La síntesis de Ollama, los embeddings y la activación para visitantes corresponden a evaluaciones posteriores.

## Insumos y contrato del ensayo

Usar las copias locales en `runtime/pdf-collection/pdfs/` y las URL, identificadores y versiones de `runtime/pdf-collection/manifest.jsonl`. Las páginas de este plan se cuentan desde 1 en el PDF. Los prefijos siguientes seleccionan los archivos. Verificar el SHA-256 completo contra el manifiesto antes de extraer.

| Clave | Prefijo | Original y alcance | Páginas |
|---|---|---|---:|
| C | 3d36c0f5e8619e2d | Nuevo ingreso de ingeniería y licenciatura, septiembre–diciembre de 2026 | 6 |
| E | 4ce8d36a3a966d62 | Lineamientos de Eclass para profesores. Consultar cómo lo describe esta edición | 4 |
| M | 31abafcd04f3aa52 | Mapa de Ingeniería Mecatrónica rotulado vigente a partir de septiembre de 2024 | 1 |

**Entrada común.** Extraer bloques por página y verificar orden, títulos, listas y filas contra la página renderizada. Serializar las tablas una sola vez con encabezados y valores asociados a cada fila o columna. Generar de esa representación tanto el texto lineal como los límites estructurales. Registrar cualquier corrección y su localización. Congelar esta entrada antes de segmentar. Así una mejora en la lectura de columnas beneficia a ambas variantes.

**A · Ventana fija.** Por documento, cortar la secuencia Unicode normalizada en tramos contiguos de hasta 1 000 caracteres, sin solapamiento. Conservar posiciones de inicio y fin, aunque el corte atraviese una oración. **B · Estructura.** Agrupar elementos contiguos del mismo apartado hasta el mismo máximo. Conservar juntos el paso y su condición o la fila y sus encabezados. Ante un elemento mayor, dividir por párrafos u oraciones y, solo como último recurso, por longitud. Registrar las divisiones forzadas. Ambas variantes reciben el mismo título y periodo como metadatos de búsqueda y cita. Contabilizar cualquier encabezado repetido en el presupuesto de contenido.

**Búsqueda.** Un índice experimental por variante con los tres documentos juntos. Reutilizar la tokenización y puntuación BM25 de la rama sobre fragmentos independientes. La ingesta operativa actual espera resúmenes cortos: usar un adaptador de ensayo y conservar el control de revisión del kiosco. Consultar el texto literal de la pregunta, sin filtros por documento, historial ni respuestas de referencia. Ordenar empates por ID estable. Entregar hasta dos pasajes y 2 000 caracteres de contenido en total. Guardar también la longitud realmente devuelta.

## Secuencia de tareas y entregables

| Tarea | Depende de | Acción y salida esperada | Criterio de aceptación |
|---|---|---|---|
| P01 · Fijar fuentes | — | Ingeniería crea inventario en runtime/chunking-pilot/ con hash, URL, versión y páginas | Tres hashes coinciden con el manifiesto y se pueden abrir las 11 páginas. Una discrepancia detiene el uso de esa copia. |
| P02 · Verificar extracción | P01 | Extraer texto con pdftotext -layout y revisar visualmente tablas y procedimientos. Guardar bloques con página y localizador | Cada respuesta del banco se puede reconstruir desde la extracción. Si se pierde una relación, corregir y repetir para ambas variantes. Una página ilegible queda documentada y excluida hasta resolverla. |
| P03 · Congelar referencias | P02 | La persona revisora coteja el banco con los PDF. Anota página, sección, pasajes alternativos y hechos obligatorios | Cada caso queda confirmado, corregido o excluido con motivo antes de consultar BM25. Guardar versión y hash del banco. |
| P04 · Preparar A y B | P02 | Ingeniería genera dos inventarios de fragmentos con ID, texto, páginas, posiciones y método | Los dos cubren el mismo texto fuente. Todo fragmento remite al original, cumple el límite y pertenece a una sola versión. Reconstruir dos veces produce los mismos IDs y contenidos. |
| P05 · Ejecutar comparación | P03, P04 | Buscar todas las preguntas en ambos índices. Guardar configuración, versiones y resultados en runtime/chunking-pilot/ | Una fila por pregunta y variante, incluso cuando no hay coincidencia. Registrar posición, longitud, texto e IDs. Misma consulta, presupuesto y configuración de ranking. |
| P06 · Calificar a ciegas | P05 | Presentar los pares en orden alternado sin etiqueta de método. El revisor puntúa y explica empates y discrepancias | Cada acierto enlaza a los pasajes que contienen todos los hechos necesarios. Registrar por separado errores de extracción, corte, ranking y cita. |
| P07 · Decidir y reproducir | P06 | Ingeniería consolida resultados por fuente, lista de fallos, costo y recomendación. Revisor comprueba las discrepancias | Un segundo recorrido sobre entradas congeladas reproduce los rankings. El responsable registra continuar con A, ensayar B en más fuentes o repetir con correcciones identificadas. |

## Banco común de desarrollo

Las respuestas son referencias preliminares obtenidas de las copias locales. A y B reciben exactamente la misma pregunta. Se acepta cualquier pasaje del mismo original que sustente la respuesta completa. El revisor puede añadir localizaciones equivalentes antes de congelar el banco.

| ID | Pregunta para el buscador | Hechos necesarios para puntuar completa | Localizador |
|---|---|---|---|
| C1 | En la convocatoria de ingreso de septiembre–diciembre de 2026, ¿cuándo se podía solicitar el examen de admisión y por qué plataforma? | Del 16 de febrero al 29 de mayo de 2026, mediante SIISU aspirantes. | C p. 2, I; también p. 6, Calendario General |
| C2 | Según el calendario de esa convocatoria de ingreso de 2026, ¿en qué fechas se aplicaban el examen de admisión y el de ubicación de inglés? | Admisión del 10 al 12 de junio; inglés del 22 al 26 de junio de 2026. Cada rango asociado a su examen. | C p. 6, dos filas de aplicación |
| C3 | Para el ingreso de septiembre–diciembre de 2026, ¿qué titulación intermedia señalaba la convocatoria para Ingeniería Mecatrónica? | TSU en Automatización, asociado a Ingeniería Mecatrónica. | C p. 1, lista de programas |
| C4 | ¿Qué decía el calendario de ingreso 2026 sobre la fecha y el lugar del curso de inducción? | Ambos por definir. La respuesta correcta es la incertidumbre publicada. | C p. 6, fila Curso de Inducción |
| E1 | En los lineamientos de Eclass para profesores, ¿qué botón sigue a «Ingresar» y con qué tipo de cuenta se accede? | Botón Google y correo institucional con su contraseña. Describir el procedimiento publicado. | E p. 1, 1.1.2 a 1.1.4 |
| E2 | ¿Qué recurso de Eclass recomienda la guía docente a estudiantes que desconocen la plataforma y para qué otro público lo considera útil? | Videotutoriales para alumnos; también sirven de inducción a profesores de nuevo ingreso. | E p. 2, 2.5 |
| E3 | Según la guía de Eclass para profesores, ¿qué icono permite comprobar que el método de autoinscripción está activo? | Ojo abierto en la fila Auto-inscripción (Estudiante). | E p. 4, 4.1.7 |
| M1 | ¿Qué carrera identifica el mapa curricular de Mecatrónica y desde qué mes y año indica su vigencia? | Licenciatura en Ingeniería Mecatrónica; a partir de septiembre de 2024. | M p. 1, encabezado |
| M2 | En ese mapa de Ingeniería Mecatrónica, ¿en qué cuatrimestres aparecen Inglés V e Inglés VI, respectivamente? | Quinto y séptimo, en ese orden. Conservar la columna intermedia de estadía al interpretar la fila. | M p. 1, fila de Inglés y encabezados |
| M3 | Según el mapa de Mecatrónica de septiembre de 2024, ¿en qué cuatrimestre se ubica Diseño Asistido por Computadora? | Octavo cuatrimestre. La materia y el encabezado deben corresponder a la misma columna. | M p. 1, columna Octavo |

**Control aparte (N1).** «¿Qué fecha oficial de examen fija la convocatoria de septiembre–diciembre de 2026 para el ingreso de 2027?» La fuente trata el periodo 2026. En recuperación se anota si los candidatos son distractores y si permiten identificar el periodo. Si posteriormente se prueba el asistente completo, se espera abstención sobre 2027. Encontrar una fuente parecida es posible aun cuando la respuesta solicitada esté ausente.

## Puntuación y decisión

Para cada uno de los diez casos respondibles, asignar **2** si la unión de los dos pasajes sustenta todos los hechos, con sus relaciones correctas, y sus citas permiten localizarlos; **1** si hay evidencia pertinente pero incompleta; **0** si falta evidencia pertinente o los datos quedan asociados al periodo, persona o columna equivocados. Registrar aparte una cita defectuosa y explicar por qué impide el 2. La persona califica lo que permiten leer los pasajes, sin completar huecos con el banco de respuestas.

Informar completos/10, completos por fuente (4, 3 y 3), parciales, errores críticos y pares donde solo A o solo B obtuvo 2. Registrar caracteres y páginas devueltos, número de fragmentos y tiempo de indexación en el mismo equipo. N1 se informa aparte. Una fecha de otro ciclo presentada como aplicable o una materia asignada a otra columna cuenta como error crítico.

**Regla propuesta.** Ampliar B a una segunda muestra si recupera más casos completos que A sin introducir errores críticos nuevos ni perder trazabilidad. Si empatan, mantener A como referencia y examinar los desacuerdos por documento. Si ambos fallan la misma tabla, comprobar la extracción antes de cambiar el buscador. Si el pasaje correcto existe completo y queda fuera de los dos primeros, clasificar el fallo como ranking y reservarlo para comparar embeddings. Registrar el resultado aunque contradiga la hipótesis.

**Pendiente de decisión humana.** Asignar revisor y fijar antes de P05 si se acepta la regla propuesta. Este banco publicado sirve para desarrollo. Para una decisión de despliegue, reservar preguntas nuevas y versiones documentales adicionales antes de ajustar los métodos. El informe del piloto solo acredita el comportamiento observado en estas tres copias.
