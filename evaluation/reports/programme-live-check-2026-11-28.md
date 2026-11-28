# Consultas reales al kiosco con abreviaturas

Se ejecutaron 14 consultas HTTP contra el kiosco local, su catálogo de 38 PDF y su sesión real. Las preguntas de duración, asignaturas y estadías usan la extracción estructurada; las dos consultas generales recorren la recuperación y selección del modelo configurado, Qwen2.5 32B. No se cambió su configuración ni se sustituyeron sus respuestas por motores simulados.

## Resultados revisados

| Grupo | Resultado |
| --- | --- |
| Duración con IM, ITI, ITIID, TI, IMA, ITM e ISA | Correctas: 10 cuatrimestres y citas de la carrera correspondiente |
| Duración con LCIA | Correcta: 11 cuatrimestres incluyendo propedéutico BIS |
| Duración con «carrera de LA» | Correcta: 10 cuatrimestres, Administración |
| Mecatrónica por nombre completo | Correcta: 10 cuatrimestres |
| Seguimiento de primer cuatrimestre | Siete materias de Mecatrónica con citas del plan, sin mezcla de Inglés II ni otra carrera |
| Seguimiento de estadías | Sexto y décimo con citas de las filas correspondientes, sin subtotales repetidos |
| Profesores de ITI | Parcial: cita un docente de TI, pero añade el director de carrera y presenta campos de tabla sin depurar. 44.21 s |
| Requisitos para ingresar a IMA | Fallida: responde información insuficiente. 33.60 s |

Balance funcional: 12 correctas, una parcial y una fallida. Las primeras doce consultas tardaron aproximadamente 0.01 segundos cada una en esta ejecución local; no es una medición de rendimiento del sistema completo ni acredita latencia del generador. El control automático solo comprueba estado, presencia de citas y valores esperados donde se especificaron; la evaluación funcional de las preguntas generales fue manual.

Los resultados detallados, las citas y los tiempos están en `runtime/programme-live-check-2026-11-28.json`, con `basic_check_passed` separado de `review_result`. La sesión técnica se cerró al terminar. Las preguntas son casos de diagnóstico explícitos, no conversaciones de visitantes.

## Pendientes observados

El reconocimiento de abreviaturas ya se aplica a la búsqueda general, pero no garantiza recuperación y respuesta suficientes en todas las categorías. Falta resolver la pregunta de requisitos de IMA, depurar la selección de filas de docentes y mejorar la latencia de las consultas que utilizan el modelo general. No se hicieron correcciones de código ni se publicaron cambios en este ensayo.
