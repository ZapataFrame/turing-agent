# Primer conjunto público M1

Estado: documentos y entidades `review_pending`; casos preparados, no ejecutados contra un RAG. No es corpus aceptado ni oferta/calendario vigente confirmado. La [investigación](../../../docs/research/m1-public-source-update.md) describe fuentes, acceso y límites.

- `documents/`: cuatro resúmenes propios atribuidos con URL, fechas, vigencia y captura/hash. Las fuentes de oferta y admisión son históricas; las portadas sin actualización declarada conservan vigencia desconocida.
- `entities.json`: ocho entidades con evidencia por documento/versión. No incluye directorio de profesores no corroborado ni ubicación interior del kiosco.
- `development.jsonl`: ocho casos para desarrollar recuperación/respuesta.
- `reserved.jsonl`: cuatro casos apartados antes de ajustar prompts/recuperación. Su publicación no impide auditarlos, pero no deben usarse para ajustar el sistema y luego presentarse como evaluación independiente.
- `document.schema.json` y `case.schema.json`: restricciones estructurales; no sustituyen revisión de fidelidad o vigencia.

Los resultados esperados se refieren a este corpus y a la política acordada, no a todo lo que podría existir en la universidad. No hay conflicto real documentado: se declara esa falta de cobertura en vez de inventar información universitaria. Inyección y conflictos artificiales se especifican como futuras pruebas técnicas aisladas en M4, fuera de estos hechos públicos.

Las capturas de fuentes están fuera de Git, en `runtime/sources/`. Un clon puede comprobar estructura y referencias sin ellas; `--check-captures` exige tener las cuatro capturas autorizadas y verifica hashes, sin descargarlas implícitamente. Una captura `web_tool_summary` es un resumen de lectura y no bytes originales del servidor; su reproducibilidad tiene ese límite.

Comprobación desde la raíz, con las herramientas previamente preparadas:

```bash
uv run --project tools/artifact-checks --locked --offline python scripts/check_m1_artifacts.py
uv run --project tools/artifact-checks --locked --offline python scripts/check_m1_artifacts.py --check-captures
```

No ejecutar ingesta de producción ni activar documentos `review_pending` por pasar estas comprobaciones. Faltan cobertura actual, documentos suficientes del sitio principal/SIISU y directorio, método/datos para estimaciones y revisión humana M1-08. La abstención se conserva cuando falte evidencia.
