# 0027 — Guías de trámites vinculadas a secciones documentales

Aceptada el 6 de diciembre de 2026 por solicitud del usuario. Complementa la decisión 0026.

## Problema

La pregunta sobre cómo obtener constancia de estudios y kárdex recuperaba tarifas y un certificado distinto. La selección y el verificador aceptaban fragmentos relacionados sin contener los pasos. El redactor podía trasladar el plazo de un documento a otro. Algunos pasos quedaban bajo encabezados huérfanos «Pasos» del PDF y no se recuperaban junto con su apartado padre.

## Recorrido

`apps/backend/procedures.py` mantiene vocabulario de trámites y selectores de títulos y secciones. No contiene tarifas, teléfonos, correos ni respuestas institucionales. Obtiene información exclusivamente de versiones activas del catálogo, respetando filtros de periodo y vigencia. Agrupa cada encabezado con sus continuaciones y pasos huérfanos en orden documental, sin cruzar el siguiente apartado ni la versión.

Se separan la solicitud de pasos, el costo y el plazo. Las filas de tarifas y las condiciones específicas se vinculan por el nombre del trámite; certificado, constancia e historial no son equivalentes. Las traducciones y duplicados no se confunden con la emisión original. Se conservan los nombres de los plazos compartidos, por ejemplo kárdex e historial, y se excluye de esos pasos la entrega digital específica de constancia. La normalización deja de convertir «servicio social» en «servicios social» y recompone cortes tipográficos de palabras para comparar y presentar el texto.

Los hechos y condiciones se presentan en bloques identificados por trámite, título y periodo de fuente. La guía lleva metadato interno `verbatim`: no pasa por la reformulación del modelo. Las preguntas divididas conservan ese tratamiento al combinar sus resultados. El contrato JSON público no cambia; las citas siguen siendo las de los fragmentos originales y se validan contra la generación activa antes de entregar. El texto y el audio retienen el mismo mecanismo de cancelación, idempotencia y retirada de documentos.

Encontrar solo una tarifa, formatos o requisitos no se presenta como haber encontrado un procedimiento completo. La respuesta conserva lo respaldado y avisa de la cobertura parcial. Si no hay respaldo, se abstiene. Se pide precisar cuando hay más de dos trámites, versiones con procedimientos distintos, tarifas incompatibles o se supera el límite de texto o citas. Las rutas previas de becas y pagos se conservan. Los controles de seguridad, privacidad y alcance preceden a la recuperación; estas guías orientan y no tramitan solicitudes ni acceden a expedientes.

## Verificación y límites

El inventario técnico está en `evaluation/datasets/procedures.json`; el evaluador HTTP local es `python -m evaluation.run_procedure_checks`. Usa el catálogo activo, modelo bloqueado para selección y verificación, composición de pagos simulada con fallback, sin web ni audio. Guarda resultados en `runtime/procedure-evaluation/`. Los casos incluyen trámites individuales, constancia y kárdex juntos, preguntas separadas, costo, plazo, falta de pasos y aclaraciones. Las pruebas con documentos sintéticos verifican el apartado padre, fuentes, idempotencia, retirada y ausencia de inferencia para las guías.

El corpus sigue sujeto a la decisión 0015. Un resultado técnico correcto no certifica vigencia institucional ni completa los procedimientos que faltan en los PDF. Ampliar los selectores y los casos al incorporar otros trámites y documentos; no suplir los vacíos con conocimiento del modelo.
