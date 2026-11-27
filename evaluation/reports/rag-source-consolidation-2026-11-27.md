# Consolidación de las fuentes LaTeX del prototipo

Fecha: 27 de noviembre de 2026.

## Cambio realizado

Se reemplazaron los 38 LaTeX de `docs/rag-sources/` por sus versiones completadas de los lotes 1–7: cinco documentos del lote 1, ocho del lote 2, doce de los lotes 3–4, seis planes del lote 5, seis temarios del lote 6 y un documento del lote 7. No hubo nombres duplicados ni archivos sin correspondencia. Las fuentes copiadas son idénticas, byte por byte, a las de sus lotes.

Se conservaron los seis manifiestos originales en `docs/rag-sources/provenance/` y se actualizaron las versiones y hashes de fuentes en `document-control.json`. Los hashes de las ediciones previas se distinguen de los actuales. Los registros de procedencia y aprobación permanecen externos al PDF.

Se actualizaron el README y el registro de pendientes para describir las fuentes consolidadas. El registro anterior de verificación pública se conservó como antecedente en `provenance/public-source-review-2026-11-27.md`. La plantilla, los logotipos y la receta de compilación permiten generar los PDF desde las fuentes de esta carpeta. Un `.gitignore` local excluye PDF y auxiliares.

El respaldo de los archivos anteriores está en `runtime/rag-source-consolidation-2026-11-27/before/`, fuera de Git.

## Verificación realizada

- Compilación de los 38 documentos con XeLaTeX, dos pasadas: 38 PDF y 177 páginas en `runtime/rag-pdfs/`.
- Auditoría de texto seleccionable, Open Sans, etiquetas de página y ausencia de desbordamientos horizontales mayores a 10 puntos. Los 37 documentos sin incidencias pasaron en la ejecución completa.
- El documento de pagos produjo un falso positivo por el término legítimo «devoluciones». Se retiraron los conceptos financieros `SPEI` y `devoluciones` del filtro de ruido técnico del script de la skill y se repitió compilación y auditoría del documento afectado: resultado correcto.
- Comparación de texto extraído con Poppler: los 38 PDF reconstruidos tienen exactamente el mismo texto que sus correspondientes PDF completados originales.
- Inspección visual de la primera página de admisión y páginas interiores del plan y temario de Mecatrónica: presentación legible y tabla dentro de los márgenes.
- Correspondencia completa entre manifiestos, documentos, versiones y hashes de fuentes; JSON válidos; sintaxis Bash y `git diff --check` correctos. Git ignora los PDF tanto en `runtime/` como en la carpeta de fuentes.

Evidencia detallada local: `runtime/rag-source-consolidation-2026-11-27/source-audit.json`, `verification.json`, `build.log`, `payments-recheck.log` y `visual/`.

## Límites

La consolidación aplica el alcance de la decisión 0015. No activa el corpus en el catálogo, no modifica la ingesta ni acredita revisión humana, extracción con Docling o evaluación de recuperación. No se crearon commits ni se publicaron cambios remotos durante este incremento.

## Limpieza posterior autorizada

Tras comprobar nuevamente los hashes y la igualdad de las 38 fuentes, se eliminaron las seis colecciones completadas, el lote 6 incompleto, el ZIP general antiguo, las vistas previas de ediciones anteriores y los respaldos de LaTeX sustituidos. Los manifiestos ya estaban conservados en `docs/rag-sources/provenance/`; antes de limpiar se conservaron también las seis auditorías de compilación y el detalle de unidades completadas del lote 6.

Se retiraron 534 archivos, con 115.16 MiB de contenido. Se conserva una sola colección final de 38 PDF en `runtime/rag-pdfs/`, las fuentes públicas descargadas y los archivos operativos del kiosco. El respaldo `before/` mencionado en el registro de consolidación anterior ya fue eliminado; permanecen sus hashes en el control y el registro de verificación. El inventario exacto de limpieza está en `runtime/rag-source-consolidation-2026-11-27/cleanup.json`.
