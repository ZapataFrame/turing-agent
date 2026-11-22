# Primer conjunto público M1

Corpus JSON de demostración. Sus documentos y entidades siguen en `review_pending`. La [investigación](../../../docs/research/m1-public-source-update.md) describe fuentes, acceso y límites. La [operación del catálogo PDF](../../../docs/operations/local-pdf-rag.md) tiene su propio flujo de publicación.

- `documents/`: diez resúmenes propios atribuidos con URL, fechas, vigencia y captura/hash. Las fuentes de oferta y admisión son históricas; las portadas sin actualización declarada conservan vigencia desconocida.
- `entities.json`: quince entidades y cinco relaciones con evidencia por documento/versión. Incluye dos contactos docentes publicados en LCIA y la portada SIISU; no incluye ubicación interior del kiosco ni garantiza actualidad de adscripciones.
- `development.jsonl`: dieciséis casos para desarrollar recuperación/respuesta.
- `reserved.jsonl`: seis casos apartados antes de ajustar prompts/recuperación. Su publicación no impide auditarlos, pero no deben usarse para ajustar el sistema y luego presentarse como evaluación independiente.
- `document.schema.json` y `case.schema.json`: restricciones estructurales; no sustituyen revisión de fidelidad o vigencia.

Los resultados esperados se refieren a este corpus y a la política acordada, no a todo lo que podría existir en la universidad. No hay conflicto real documentado: se declara esa falta de cobertura en vez de inventar información universitaria. Inyección y conflictos artificiales se especifican como futuras pruebas técnicas aisladas en M4, fuera de estos hechos públicos.

Las capturas de fuentes están fuera de Git, en `runtime/sources/`. Un clon puede comprobar estructura y referencias sin ellas; `--check-captures` exige tener todas las capturas autorizadas y verifica hashes, sin descargarlas implícitamente. Una captura `web_tool_summary` es un resumen de lectura y no bytes originales del servidor; su reproducibilidad tiene ese límite.

Comprobación desde la raíz, con las herramientas previamente preparadas:

```bash
uv run --project tools/artifact-checks --locked --offline python scripts/check_m1_artifacts.py
uv run --project tools/artifact-checks --locked --offline python scripts/check_m1_artifacts.py --check-captures
uv run --project tools/artifact-checks --locked --offline python scripts/corpus_review.py
```

No ejecutar ingesta de producción ni activar documentos `review_pending` por pasar estas comprobaciones. Las nuevas páginas originales de oferta, aspirantes 2026, LCIA y SIISU amplían cobertura; el proceso 2026 ya terminó y las demás páginas no declaran actualización. Faltan revisión humana M1-08, ratificación de vigencia cuando sea necesaria, plano interior y revisión de la estimación histórica en borrador. La abstención se conserva cuando falte evidencia.

`reviews.json` contiene el registro de decisiones humanas, inicialmente vacío. `scripts/corpus_review.py` lista los pendientes. El [procedimiento](../../../docs/architecture/m1-corpus-review.md) explica cómo calcular el digest vigente y exige coincidencia del registro antes de aceptar un marcador `reviewed`. El catálogo `config/sources.json` registra cada fuente pública del conjunto.

El [contraste local](../../reports/m1-local-audit.md) registra cobertura, comprobaciones y fuentes pendientes. La [estimación en borrador](../../../docs/research/m1-admission-history.md) queda fuera de los datos utilizables por el kiosco.
