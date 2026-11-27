# Procedencia de los documentos consolidados

Los seis manifiestos `completed-batch*.json` describen el origen de los lotes 1–7. Los archivos con sufijo `-build-audit.json` conservan sus resultados históricos de compilación. `completed-batch-six-inferred-units.json` y `completed-batch-six-content-completion.md` conservan el detalle de las unidades completadas.

Las carpetas originales `runtime/completed-batch*/` y `runtime/prepared-batch-six/` se eliminaron el 27 de noviembre de 2026 tras comprobar la igualdad de las 38 fuentes consolidadas y preservar estos registros. Las rutas de esas carpetas y las de `base_source` dentro de los manifiestos son históricas. Los hashes de las fuentes actuales se consultan en `../document-control.json`.

Los PDF se reconstruyen desde los LaTeX de `docs/rag-sources/` con el script documentado en el README de esa carpeta. Estos registros de control no se cargan al RAG.
