# 0001 — Corpus sintético durante el prototipo

Estado: decisión histórica sustituida el 2026-11-18 por la [decisión 0003](0003-public-knowledge-corpus.md), por instrucción del usuario de utilizar únicamente información pública real. El texto siguiente conserva el antecedente; ya no autoriza crear el corpus universitario sintético.

## Contexto

El objetivo inmediato es desarrollar y probar el kiosco con LivLiv y Ollama. La integración de información oficial de la UPV se difiere.

## Decisión

El corpus puede inventarse y se considera la fuente de verdad del RAG dentro del prototipo. El agente debe responder de forma natural a partir de esa evidencia, sin necesitar contrastarla con la web en cada consulta. La invención ocurre al preparar los documentos, no al completar respuestas sin respaldo.

Cada documento deberá incluir al menos `document_id`, `title`, `source_type: synthetic` y `version`. Las referencias apuntarán al identificador local. No se crearán URLs oficiales falsas. Los ejemplos sobre personal usarán identidades ficticias y no datos sensibles de personas reales.

El entorno de demostración identificará que utiliza conocimiento simulado; no hace falta repetirlo en cada frase del agente. Los documentos y conjuntos de evaluación conservarán esa distinción.

## Consecuencias

Se pueden evaluar recuperación, fidelidad al corpus, citas, abstención y conversación. Los resultados no miden exactitud factual sobre la UPV real. La posterior incorporación de fuentes oficiales requerirá metadatos de procedencia y vigencia, un índice separado o reconstruido y un nuevo conjunto de evaluación.

## Ubicación

Los corpus pequeños y casos revisables se versionarán en `evaluation/datasets/`. Índices, descargas masivas y modelos irán en `runtime/` o almacenamiento externo configurable. No se incluye aún contenido sintético: su temática y contratos se definirán en el primer incremento.
