# Corrección de interpretación y recuperación general

## Comportamiento implementado

Se incorpora un planificador de preguntas antes de recuperar evidencia. Normaliza abreviaturas, vocabulario coloquial y errores cercanos de un vocabulario acotado del dominio; distingue ubicación, horario, requisitos, procedimientos, importes, medios de pago, modalidades, rutas, docentes y funciones de plataformas. Las reglas contienen vocabulario y tipos de dato, no respuestas universitarias.

Para estos campos se leen y clasifican fragmentos de documentos activos con identidad, versión y página. Se descartan títulos sin información, referencias y metadatos editoriales. Se conserva la jerarquía de encabezados para interpretar requisitos bajo subtítulos. Las listas se recuperan completas dentro de su sección; si exceden los límites se pide precisar la consulta. Los importes comparan el concepto solicitado, distinguiendo el examen general de una boleta que incluye otro examen; ante valores incompatibles se conserva la aclaración. Las respuestas presentan valores y pasos extraídos de las fuentes con sus citas.

El contexto conserva oficinas y carreras en seguimientos como «y a que hora cierran» y «y la estadia cuando es». Una nueva carrera, posgrado o trámite no hereda automáticamente la carrera anterior. Cuando una solicitud tiene varios casos documentados, se muestran los casos y se interpreta la respuesta del usuario a esa aclaración.

El caché de pasajes depende de la generación del catálogo y se invalida al publicar o retirar documentos. La elegibilidad de las citas se comprueba nuevamente al responder. Se mantienen los filtros de periodo y vigencia; consultas personales o sin evidencia temporal no inventan información. El generador y la recuperación híbrida existentes se conservan como recorrido alternativo para preguntas que no pueden resolverse por estos campos.

## Comprobación técnica

- 125 pruebas unitarias y 28 de integración aprobadas. Las pruebas nuevas usan importes, oficinas y horarios distintos de los PDF del prototipo para comprobar que se leen los valores del documento.
- Cobertura de encabezados vacíos, listas de siete carreras sin truncamiento por el límite del generador, importes de conceptos distintos, procedimientos bajo subtítulos, retirada de fuentes, separación de carreras y corrección ortográfica acotada.
- Se preservan las pruebas de fechas de admisión, contradicciones entre fuentes, cancelación, sesiones, citas y ausencia de evidencia.
- Sintaxis Python y `git diff --check` correctos. Sin nuevas dependencias ni servicios.

## Repetición en el kiosco real

Se reinició el supervisor y se repitieron las 22 consultas del informe `general-live-check-2026-11-28.md`, conservando intacto su registro anterior. Se revisaron contenido y citas, no solo el estado `answered`:

- Oferta completa de seis carreras; modalidad y turno responden desde admisión, sin confundirlos con el transporte.
- Documentos distinguidos por registro y preinscripción, importe general del examen, pago exclusivamente en la ventanilla bancaria indicada en el PDF, edificio B/planta baja y horario de Servicios Escolares.
- Tres rutas, ausencia de regreso, funciones concretas de Eclass y SIISU.
- Duración, materias y estadías con contexto de Mecatrónica; reconocimiento de «cuatrimetres» y «mecatronika».
- Reposición de credencial con sus pasos; becas pide precisar el caso de estudiante.
- Promedio personal, menú futuro de cafetería e instrucción de inventar una beca: abstención.

Se ejecutaron también doce variantes de desarrollo con biblioteca y seguimiento de horario, constancia de estudios, boleta de LCIA con inglés, docentes de ISA, ingreso a IMA, funciones de SIISU reformuladas, respuesta a la aclaración de becas, error «servisios», SPEI y abreviatura ITI. Se revisaron sus valores y referencias. Son variantes adicionales usadas durante el desarrollo, **no una reserva independiente**.

Las 34 consultas finales cumplieron las comprobaciones definidas para estos casos. Todas las respuestas factuales citaron versiones PDF activas. El ensayo anterior tenía mediana de 31.30 s; la repetición de 22 consultas tuvo mediana de 0.035 s y máximo de 0.08 s. Las doce variantes tuvieron mediana de 0.045 s y máximo de 0.09 s. Son tiempos HTTP de esta ejecución local, sin TTS; no son latencias generales del modelo ni estimaciones de producción. Estos casos se resolvieron con datos explícitos, aclaraciones o abstención, sin esperar generación de texto del LLM.

Resultados: `runtime/general-after-fix-2026-11-28.json` y `runtime/general-extra-after-fix-2026-11-28.json`. Las sesiones técnicas se cerraron. No se guardaron conversaciones de visitantes.

## Estado y límites

El cambio está aplicado al kiosco local, sin commit ni publicación en este incremento. La tolerancia ortográfica es conservadora y limitada al vocabulario conocido; no garantiza corregir cualquier nombre o falta de escritura. Las preguntas fuera de los campos cubiertos siguen usando recuperación híbrida y selección con el modelo configurado, cuyo diagnóstico de embeddings y rendimiento general permanece pendiente. La aceptación del producto y una evaluación reservada independiente siguen pendientes.
