# Base del proyecto y alcance para revisión

Estado: fase 0 documental completada por indicación del usuario. Datos de equipo y dirección del avatar aportados por el usuario; alcance detallado propuesto para su evaluación en M1. Sin implementación ni validación de rendimiento o audio. Las verificaciones posteriores están desglosadas en el [roadmap](../../ROADMAP.md).

## Equipo candidato

| Elemento | Información proporcionada |
| --- | --- |
| CPU | AMD Ryzen 7 5800X, 8 núcleos |
| RAM | 32 GB |
| GPU | NVIDIA GeForce RTX 4060 Ti, 8 GB de VRAM |
| Sistema operativo | Windows 11 Pro de 64 bits |
| Pantalla | MSI G273, resolución de uso 1920 × 1080 |
| Micrófono de pruebas | Integrado en los audífonos del usuario |

Esta PC es candidata, todavía no el equipo definitivo. La información es declarada por el usuario; no se ha inspeccionado el equipo ni ejecutado mediciones. La selección de modelos, cuantización y reparto de recursos entre LLM, voz y avatar requiere pruebas conjuntas.

Pendientes: confirmar PC definitiva, ubicación física, montaje y altura de pantalla, método de interacción con los controles, micrófono y altavoces del kiosco. No se ha confirmado interacción táctil.

## Entorno acústico

Probar en el lugar de instalación en un momento tranquilo y otro de mayor ruido. Comprobar que se entienden las consultas y que las respuestas se escuchan con claridad a la distancia de uso prevista. Los audífonos actuales permiten pruebas preliminares, pero no validan la instalación final.

En cada prueba registrar equipo de audio, distancia, condiciones de ruido, consultas utilizadas, errores de transcripción, comprensión de la respuesta audible y observaciones de las personas participantes. Los umbrales de aceptación quedan pendientes de acuerdo; no hay resultados medidos todavía. No conservar audio o conversaciones por defecto.

## Alcance de consultas propuesto

La intención indicada por el usuario abarca preguntas básicas, información universitaria, procesos, profesores, matrículas, mapa y ubicación del kiosco. Se propone la siguiente delimitación para revisión:

| Categoría | Consultas de ejemplo | Comportamiento propuesto |
| --- | --- | --- |
| Uso del kiosco | «¿Qué puedo preguntarte?», «¿Cómo inicio otra consulta?» | Explicar sus funciones y controles a partir de información del producto versionada. |
| Información general de la universidad | «¿Qué carreras hay?», «¿Qué servicios ofrece la biblioteca?» | Responder con los datos y horarios disponibles en el corpus. |
| Procesos universitarios | «¿Cómo me inscribo?», «¿Qué necesito para reinscribirme?» | Explicar pasos, requisitos, fechas y área responsable solo cuando consten en los documentos. El alcance inicial es informativo; realizar trámites requiere una decisión posterior. |
| Profesores y áreas | «¿Dónde está el cubículo del profesor?», «¿A qué área pertenece?» | Consultar información institucional pública verificada y pertinente a la función del personal; no inventar identidades ni acceder a datos privados. |
| Mapa y destinos | «Muéstrame el mapa», «¿Dónde está la biblioteca?» | Mostrar un mapa público verificable, disponible localmente cuando se prepare, y señalar destinos documentados. No dar indicaciones de recorrido si el mapa no las respalda. |
| Ubicación del kiosco | «¿Dónde estoy?», «¿En qué edificio estamos?» | Usar la ubicación configurada de ese kiosco, vinculada a un punto del mapa. No presupone GPS ni seguimiento del visitante. Si falta la configuración, indicar que la ubicación no está disponible. |
| Preguntas básicas fuera de esos temas | «¿Puedo hacer preguntas generales?» | Pendiente delimitar qué temas adicionales se incluirán en el corpus. La amplitud de la pregunta no habilita respuestas sin evidencia. |

En todos los casos: responder desde evidencia recuperada, citar identificadores válidos y pedir precisión ante ambigüedad. Si falta evidencia o hay contradicciones sin resolver, explicarlo sin completar los vacíos. Los datos del mapa y la ubicación también deben tener referencias resolubles.

La instrucción del 2026-11-18 sustituye el corpus sintético por información pública real, según la [decisión 0003](../decisions/0003-public-knowledge-corpus.md). El mapa, edificios, directorio y procedimientos deben estar respaldados por fuentes verificables; los datos ausentes quedan pendientes y no se inventan. Las decisiones de alcance se recogerán en el [cuestionario](../architecture/m1-scope-questionnaire.md).

## Condiciones offline propuestas

Pendiente de aprobación: una vez instalados los componentes y descargados los modelos y recursos autorizados, realizar la consulta por texto y voz, recuperación, visualización del mapa y animación con recursos locales, sin necesitar Internet durante la atención. Las descargas iniciales y las actualizaciones serían tareas de preparación o mantenimiento separadas.

No hay una garantía offline validada. Deben comprobarse las dependencias de todos los componentes, incluidos LivLiv y sus recursos. No activar servicios cloud ni envíos externos implícitos. La validación posterior incluirá arranque sin Internet y revisión de conexiones externas.

## Avatar

Dirección indicada por el usuario: personaje personalizado con forma de jaguar, por su relación con la mascota universitaria según lo informado. El diseño final, nombre y recursos están pendientes. Se admite como alternativa inicial un personaje ya elaborado para avanzar.

Antes de incorporar cualquiera de las opciones: comprobar compatibilidad con LivLiv, procedencia, autoría, permisos de uso y modificación y atribuciones necesarias. Revisar por separado las condiciones del personaje, código, modelos y voces. La propuesta del jaguar no acredita autorización para utilizar un diseño o emblema institucional existente.

## Revisión pendiente del usuario

1. Aprobar o ajustar las categorías y el carácter informativo de los procesos.
2. Precisar qué significa «matrículas»: procedimiento de inscripción/obtención/recuperación o cifras públicas de estudiantes con fecha y fuente. Se excluye consultar matrículas individuales, expedientes y otros datos privados.
3. Definir si las preguntas generales se limitan a la universidad y al uso del kiosco o incluyen otros temas concretos.
4. Aprobar o ajustar la operación local propuesta y la separación de descargas y actualizaciones.

La fase 0 queda cerrada como base documental por indicación del usuario. Los pendientes pasan al roadmap: aclaración del alcance y condiciones offline en M1; evaluación de voz en M6; elección inicial y derechos del avatar en M7; confirmación del equipo y montaje definitivos en M8; pruebas acústicas y aceptación en sitio en M9. Este cierre no da por realizadas esas verificaciones ni por aprobadas las propuestas pendientes.
