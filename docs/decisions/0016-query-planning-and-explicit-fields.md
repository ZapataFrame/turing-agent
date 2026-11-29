# 0016 — Planificación de preguntas y lectura de campos explícitos

Fecha: 28 de noviembre de 2026. Estado: implementada localmente para atender la corrección solicitada por el usuario; revisión pendiente.

## Contexto

Las pruebas del corpus detectaron selección de encabezados sin respuesta, listas truncadas, confusión entre clases y transporte y pérdida de contexto en preguntas coloquiales. El recorrido de selección con un modelo de 32B tardaba decenas de segundos incluso para datos escritos en una fila.

## Decisión

Añadir un planificador por tipo de dato antes de la recuperación general y leer campos y secciones de las versiones activas para ubicaciones, horarios, requisitos, procedimientos, importes, listas, docentes y funciones. Las reglas contienen vocabulario y formatos, nunca los valores universitarios de respuesta. Conservar documento, versión, página y elegibilidad al producir texto extractivo. Agrupar filas del mismo documento y sección, respetar encabezados padre y pedir aclaración cuando el concepto o el caso no estén determinados.

Mantener el recorrido híbrido y el selector existente para consultas sin lectura explícita suficiente. Usar un caché por generación, invalidado por cambios de catálogo. Normalizar abreviaturas y errores cercanos de un vocabulario acotado antes de resolver seguimientos; preservar artículos, pronombres y cambios de tema. No se añade otra dependencia, modelo ni servicio.

## Alternativas y consecuencias

Aumentar solo top-k no resuelve la selección de encabezados ni asegura listas completas. Cambiar únicamente el modelo no identifica las filas ni conserva condiciones de cada importe. Se adopta una capa extractiva con citas para los datos estructurados, conservando el generador como alternativa. La ampliación requiere pruebas de categorías, casos nuevos y separación entre desarrollo y reserva; el buen resultado del banco conocido no acredita cobertura universal.

Evidencia y límites en el [informe de corrección](../../evaluation/reports/general-retrieval-fix-2026-11-28.md).
