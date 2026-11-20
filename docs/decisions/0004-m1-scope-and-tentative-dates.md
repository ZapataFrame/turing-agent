# 0004 — Alcance inicial y estimaciones históricas

Estado: decisiones del 2026-11-18 aclaradas explícitamente por el usuario el 2026-11-20. Alcance definido para esta entrega: matrículas excluida, correos institucionales públicos sin verificar identidad estudiantil y estimaciones históricas no confirmadas permitidas. No constituye implementación ni autorización de inventar el corpus completo. Complementa la [decisión 0003](0003-public-knowledge-corpus.md).

## Contexto y aclaración

El cuestionario original registró prioridad a estudiantes, primera cobertura de carreras/admisión/contacto, enlaces con finalidad y uso, datos públicos del personal, ubicación general del campus y atención local offline después de preparar recursos. El correo y la modalidad de fechas admitían interpretaciones distintas.

El 2026-11-20 el usuario indicó que no hace falta matrículas, que la información de contacto es de acceso público por estar publicada y que acepta información de estimaciones. Esto resuelve las aclaraciones sin exigirle seleccionar de nuevo opciones ya contestadas. Los antecedentes y respuestas se conservan en el [cuestionario](../architecture/m1-scope-questionnaire.md).

## Decisión

1. Excluir matrículas del alcance. No consultar ni recopilar identificadores individuales ni expedientes.
2. Mostrar nombre, cargo, carrera y correo institucional cuando estén publicados en fuentes públicas verificables y sean pertinentes al directorio. No restringir esos contactos a estudiantes verificados ni añadir autenticación estudiantil. Conservar procedencia, consulta y vigencia; no inferir contactos o adscripciones ausentes.
3. Permitir ventanas estimadas de inscripción basadas en antecedentes públicos verificados. Identificarlas como «estimación no confirmada», conservar las convocatorias históricas, sus periodos originales y el método utilizado para derivar el intervalo. No inferir una convocatoria futura oficial a partir de años anteriores.
4. Distinguir procedencia de una estimación de `official_public`: citar los antecedentes como base del cálculo, no como publicación oficial del intervalo futuro. Definir los campos precisos en los contratos M1-03/M1-04 y preparar valores en M1-05 con revisión M1-08.
5. Los rangos concretos quedan por elaborar después de leer y contrastar las fuentes. No se eligió un conjunto de fechas ficticias de demostración y no se generan valores para cubrir falta de evidencia. Si los antecedentes no bastan para justificar una ventana, indicarlo.
6. El resto del conocimiento sigue siendo público y verificable. Esta decisión no permite inventar personas, edificios, procedimientos, mapas, requisitos ni respuestas institucionales.

## Consecuencias y pendientes de implementación

El alcance y el requisito offline están acordados; la documentación se integra mediante PR #13 y no da por terminado M1. Avanzar a contratos, corpus y evaluación con los acuerdos de [alcance y operación](../architecture/m1-scope-and-offline.md).

Siguen pendientes la elaboración/revisión de ventanas estimadas, fuentes suficientes por categoría, frecuencia/responsable/procedimiento de actualización de fuentes reales, ubicación física exacta y validación offline. Son tareas de datos, operación o implementación; no se vuelven a pedir las aclaraciones de correos, matrículas o modalidad de fechas.
