# 0002 — Formatos del conocimiento y contratos de M1

Estado: propuesta integrada mediante PR #12; la selección de paquetes sigue pendiente. El cambio de origen del conocimiento se rige ahora por la [decisión 0003](0003-public-knowledge-corpus.md): usar documentos reales públicos y metadatos acordes a su origen, sin exigir `synthetic`. No aprueba alcance temático u operación offline.

## Contexto

El primer incremento necesita documentos públicos verificables con identificadores, título, versión y procedencia, y casos revisables que relacionen preguntas con evidencia esperada. El formato debe permitir validación sin decidir todavía el framework del backend. La investigación y el ensayo están en [M1-R2](../research/m1-formats-and-contracts.md).

## Decisión propuesta

- Representar cada documento del corpus pequeño como un archivo JSON UTF-8 con metadatos y contenido en el mismo objeto. Mantener separados esquema, versión del corpus y versión de cada documento.
- Guardar casos como objetos JSONL UTF-8 en archivos distintos de desarrollo y evaluación reservada; no usar la reserva para ajustar el sistema. Requerir identificadores y partición explícitos.
- Definir las restricciones de documentos, casos y mensajes mediante JSON Schema 2020-12 al realizar los contratos M1-03/M1-04 y los datos M1-05/M1-07. Resolver referencias de esquemas localmente; no descargar recursos implícitos al validar.
- Describir operaciones HTTP con OpenAPI al concretar la API; usar 3.1.2 como referencia de esta investigación y comprobar compatibilidad del framework en M2. JSON Schema y OpenAPI cumplen responsabilidades complementarias.
- Comprobar por separado unicidad, existencia y versión de documentos/fragmentos y fidelidad de afirmaciones. Un esquema válido no acredita que una cita exista ni que respalde una respuesta.

## Alternativas y motivo

Markdown con metadatos sería cómodo para textos largos, pero añade una convención editorial y un paso de extracción. Para el corpus pequeño inicial se prioriza uniformidad; no se descarta un futuro adaptador Markdown. Un array JSON de casos es válido, pero JSONL facilita revisar registros y procesarlos de manera incremental. Tipos exclusivos de un framework acoplarían los contratos a una decisión todavía pendiente.

No se seleccionan aún `jsonschema`, Ajv u otro paquete. La investigación compara sus responsabilidades, no su rendimiento ni compatibilidad ejecutada. El backend será la autoridad de validación y no dependerá únicamente del frontend.

## Consecuencias y validación pendiente

El texto JSON exige escapar comillas y saltos; JSONL exige un objeto por línea física según la convención del proyecto. Los contratos y las reglas de referencias deberán acompañarse de ejemplos válidos e inválidos. El ensayo publicado verifica sintaxis y conservación de contenido con biblioteca estándar, sin ejecutar validación JSON Schema, ingesta o RAG.

Si se incorpora un validador, fijar versión y dependencias, manifiestos y lockfiles aplicables y comprobarlo con casos positivos/negativos en el entorno elegido. No se instalan dependencias ni modelos con esta propuesta. Su adopción requiere revisión de la PR; la aceptación del corpus y los acuerdos de alcance permanecen en las tareas correspondientes de M1.
