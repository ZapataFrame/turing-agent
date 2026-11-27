# Pulido visual de los documentos PDF para RAG

Fecha de edición: 27 de noviembre de 2026.

## Alcance implementado

Se ajustaron la plantilla compartida y los 38 documentos de `docs/rag-sources/`:

- Reserva de espacio antes de secciones y subsecciones para mantener los títulos con el comienzo de su contenido; control de líneas viudas y huérfanas.
- Separadores de sección con la regla nativa de `titlesec`, evitando el párrafo adicional que permitía separar el título del contenido. Dos encabezados de cuatrimestre en los temarios de TI y Comercio Internacional reservan espacio adicional para la primera asignatura.
- Subtítulos de tablas unidos a su primera fila. Las tablas largas repiten sus columnas y añaden título y periodo del documento en las páginas de continuación.
- Tarifas con filas alternadas, mayor espacio vertical y columnas de ancho limitado, incluidos los rangos de importes.
- Referencias finales compactas. Por indicación del usuario se retiró de la ficha visible el campo de recopilación propia; se mantienen autoría, revisión, versiones, fechas y fuentes.
- Incremento de la versión de cada documento y actualización de su fecha de edición, sin modificar las fechas de consulta.

## Verificación

Comando de compilación y auditoría del lote:

```bash
bash .agents/skills/upv-official-rag-docs/scripts/build_and_verify.sh
```

Tras la inspección se recompilaron los dos temarios con reserva adicional:

```bash
bash .agents/skills/upv-official-rag-docs/scripts/build_and_verify.sh docs/rag-sources/04b-syllabi-it-digital-innovation-2024.tex docs/rag-sources/04f-syllabi-international-trade-customs-2024.tex
```

Resultado final: 38 PDF, 182 páginas, 38 auditorías `OK`, sin advertencias de la auditoría (incluidos desbordamientos horizontales mayores de 10 pt), con Open Sans y paginación consistente. La inspección visual cubrió las 38 primeras páginas y muestras interiores de tarifas, planes, admisión y los dos encabezados corregidos. Una comprobación adicional con las cajas de texto de Poppler no encontró títulos simples de sección o subsección como último bloque de contenido de página; este control no sustituye la inspección visual ni cubre todos los títulos con macros anidadas.

La comparación de los 38 archivos con una copia local anterior al cambio, descontando exclusivamente formato, versión y fecha de edición, confirmó que se conservaron el texto institucional, las referencias y las fechas de consulta.

Los PDF y los registros de compilación permanecen en `runtime/rag-pdfs/` y `runtime/rag-prep/design-build-audit.txt`. La inspección visual usa Poppler; las primeras páginas se renderizan a 150 dpi en `runtime/rag-prep/design-review/`, con muestras adicionales de tablas y páginas interiores en `runtime/rag-prep/`.

## Límites

La extracción con Poppler verifica que el PDF contiene texto; no acredita la interpretación de las tablas por Docling ni la calidad de recuperación o respuesta con Ollama. Este cambio no carga, activa ni reindexa el catálogo operativo y no constituye revisión institucional del contenido. No se modificó la aplicación.

## Ajuste editorial institucional posterior

Se simplificaron los títulos de los programas de asignatura y las etiquetas de trámites, servicios y ubicación, retirando numeraciones «Ficha» y calificativos de auditoría. La ficha final muestra únicamente actualización y periodo; el pie contiene contacto institucional y paginación. El nuevo `docs/rag-sources/document-control.json` conserva los 38 identificadores, versiones, fechas de consulta, autoría de preparación y revisión pendiente, sin atribuir aprobación institucional. Las referencias públicas permanecen en los PDF.

Se actualizó `.agents/skills/upv-official-rag-docs/SKILL.md` para mantener ese criterio en futuras ediciones. Validación ejecutada: `tools/pdf-ingestion/.venv/bin/python /home/arturo/.codex/skills/.system/skill-creator/scripts/quick_validate.py .agents/skills/upv-official-rag-docs` (`Skill is valid!`).

Se ejecutó de nuevo el comando de compilación del lote y se recompiló el temario de Mecatrónica tras ajustar el espacio de su quinto cuatrimestre. Los registros de esta edición están en `runtime/rag-prep/institutional-build-audit.txt` e `institutional-syllabus-audit.txt`. Los 38 registros internos coinciden con los metadatos de sus fuentes LaTeX; se comprobó la conservación de enlaces y contactos y la ausencia de etiquetas internas en el texto extraído. La revisión visual cubrió las primeras páginas de los 38 PDF y muestras del cierre, tablas y encabezados largos. Se mantienen los límites de validación con Poppler e ingesta Docling indicados anteriormente.
