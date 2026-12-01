# Fuentes LaTeX del corpus UPV

Las 38 fuentes LaTeX, la plantilla `upv-rag-doc.sty` y los logotipos reconstruyen el corpus del prototipo. [document-control.json](document-control.json) enumera cada documento y registra identidad, versión, procedencia y hash de su fuente. Los [manifiestos de los lotes](provenance/) conservan el origen y detalle de las adiciones. Las rutas de los materiales de origen son registros de procedencia.

La [decisión 0015](../decisions/0015-prototype-document-corpus.md) admite fuentes públicas, aportaciones del usuario y contenido elaborado. Cada PDF mantiene su presentación institucional. Las fuentes públicas respaldan las secciones que documentan. La procedencia y las adiciones se registran en los controles externos.

## Compilar y publicar

Ejecuta el script desde la raíz con XeLaTeX, Open Sans, Liberation Mono, Poppler y Python 3.

```bash
bash .agents/skills/upv-official-rag-docs/scripts/build_and_verify.sh
```

Pasa un archivo `.tex` como argumento para compilarlo individualmente. El script guarda los PDF en `runtime/rag-pdfs/` y verifica texto, fuentes y paginación. Para importar, crea el manifiesto con `scripts/prepare_prototype_manifest.py` y usa los [comandos del README](../../README.md#compilar-e-importar-el-corpus). El trabajador publica los documentos elegibles tras extraerlos e indexarlos.

Al editar, conserva las referencias, señala periodos completos, actualiza la versión y el hash en el control y comprueba tablas y páginas con Docling. La [skill del corpus](../../.agents/skills/upv-official-rag-docs/SKILL.md) describe la plantilla. Registra asuntos pendientes en el [control de información faltante](missing-info-tracker.md).
