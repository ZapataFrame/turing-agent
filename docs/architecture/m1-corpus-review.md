# M1 — Registro de revisión del corpus

Fecha: 2026-11-20. Estado: comprobación local implementada para artefactos; revisión humana e integración pendientes. No implementa autenticación, ingesta ni activación del kiosco.

## Problema y funcionamiento

Validar tipos y referencias no demuestra que una persona revisó el contenido. Tampoco basta cambiar `review_status` a `reviewed`: podría corresponder a un texto que cambió después. La comprobación cruza un registro explícito con la versión y un digest del documento exacto.

Entrada: documentos públicos y `evaluation/datasets/public/reviews.json`. Salida: documentos aprobados, pendientes y rechazados, o un error de inconsistencia. La herramienta no modifica archivos ni genera aprobaciones.

El digest SHA-256 se calcula sobre JSON UTF-8, claves ordenadas, separadores compactos y números finitos. Solo se excluye `review_status` de la raíz; contenido, URL, versión, consulta, vigencia y captura quedan incluidos. Es una convención del proyecto, no una declaración de conformidad con un estándar general de canonicalización. Cambiar cualquiera de esos datos invalida la decisión anterior.

## Decisiones y límites

Cada decisión contiene `document_id`, `document_version`, `document_digest`, `decision` (`approved` o `rejected`), `reviewer`, `reviewed_at` UTC y `notes`. No se fabrican nombres de revisores ni fechas de aceptación. El manifiesto inicial tiene `decisions: []` porque no hay decisiones humanas registradas.

- Un documento `review_pending` puede comprobarse estructuralmente, pero no pasa `--require-reviewed`.
- Un documento `reviewed` exige una aprobación coincidente; un marcador sin decisión no basta.
- Una decisión con URL, texto, versión o captura anteriores se rechaza. El historial se conserva en Git; el manifiesto representa las decisiones aplicables a los documentos actuales.
- Una aprobación registrada no cambia automáticamente `review_pending` a `reviewed` ni activa contenido.
- Se rechazan duplicados, documentos desconocidos, decisiones sin datos válidos y un corpus vacío.

El registro expresa lo declarado por el flujo de mantenimiento: no autentica a la persona, verifica firmas ni sustituye las revisiones de GitHub. Un actor con permiso para modificar ambos archivos podría falsear una declaración; por eso siguen siendo necesarias revisión independiente y reglas de publicación. No se presenta este comprobador como frontera de seguridad del backend.

## Procedimiento de revisión

1. Comparar cada documento con su fuente/captura, verificando identidad institucional, fechas, alcance de la afirmación y datos personales pertinentes. Comprobar también entidades y resultados esperados de los casos.
2. Usar la cola del informe de esta entrega para identificar documento/versión/digest; recalcular si cambió el contenido. La cola no contiene aprobaciones.
3. Si la revisión efectivamente se realizó, registrar decisión, identidad del revisor, fecha real y notas. Actualizar el marcador de documento solo con esa decisión. No copiar identidades o fechas de los tests técnicos.
4. Ejecutar la comprobación estructural y la exigencia de revisión. Si faltan decisiones, conservar pendientes explícitos. Resolver los comentarios en PR; merge y revisión del corpus son estados diferentes.

Con el entorno ya preparado, desde la raíz:

```bash
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python scripts/corpus_review.py
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python scripts/check_m1_artifacts.py --require-reviewed
```

El segundo comando debe fallar con el corpus actual pendiente: ese resultado esperado comprueba que no se afirma revisión inexistente. Los ejemplos de aprobación en los tests son fixtures técnicos, nunca decisiones de personas sobre información universitaria.

## Fundamentos y alternativas

Un marcador aislado es sencillo pero no conserva quién revisó qué versión. Una decisión vinculada solo al ID conserva atribución, pero puede quedar aplicada por error a otro texto. Se elige registro más digest del documento completo para detectar esos errores, reutilizando JSON Schema, SHA-256 y las herramientas fijadas, sin servicio externo o nuevas dependencias. La documentación de [jsonschema](https://python-jsonschema.readthedocs.io/en/stable/validate/) describe validación estructural; el digest y el protocolo son decisiones del proyecto, no una prueba automática de veracidad.
