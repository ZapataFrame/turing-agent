# Lote 5: planes de estudio para pruebas privadas

Se prepararon seis copias de los mapas 04a–04f en `runtime/completed-batch-five/`. Se usaron los mapas 2024 más recientes del inventario local `runtime/study-plans/manifest.jsonl`, sin incorporar planes anteriores. La búsqueda pública de mapas 2025 y 2026 no devolvió resultados; no acredita que no existan publicaciones posteriores. No se cambiaron asignaturas, horas ni créditos de los mapas base.

## Criterios aplicados

- Solo Comercio Internacional y Aduanas usa BIS. Su propedéutico es el cuatrimestre 0, seguido del primero al décimo: once periodos en total.
- Las estadías permanecen en sexto y décimo para las seis carreras, con 600 horas cada una.
- Administración utiliza TSU en Emprendimiento, Formulación y Evaluación de Proyectos, de acuerdo con el mapa EFEP 2024. No se sustituyó por una trayectoria de Capital Humano.
- Se añadió seriación de inglés, matemáticas cuando corresponda, proyectos integradores y cadenas de especialidad. El usuario confirmó la existencia general de seriación; las relaciones específicas se completaron para el escenario y no se presentan en el registro como verificadas públicamente.
- Cada relación usa nombres de asignaturas del mapa y conecta un cuatrimestre anterior con uno posterior. Ese orden impide ciclos. No se inventaron nuevas asignaturas para completar cadenas.

Los PDF no llevan etiqueta visible de demostración. El manifiesto externo mantiene `synthetic_demo`, exclusión del catálogo activo, hashes base y la lista de relaciones añadidas. Las referencias documentales de contexto no respaldan la seriación generada. Las fuentes públicas originales se conservan.

## Verificación

Comando: `python3 runtime/completed-batch-five/build.py`. Dos pasadas XeLaTeX por documento y auditoría de texto, Open Sans, paginación y desbordamientos horizontales mayores de 10 pt. El detalle de resultados y hashes está en `build-audit.json`. La inspección visual utiliza páginas rasterizadas a 150 dpi en `review/`. El ZIP incluye seis PDF y el manifiesto externo. No se ejecutaron ingesta, embeddings, recuperación ni activación del catálogo operativo.

Resultado: seis compilaciones `OK`, 31 páginas, Open Sans presente, paginación consistente y sin desbordamientos mayores de 10 pt. Se renderizaron e inspeccionaron las 31 páginas, incluidas las tablas de seriación. Se validaron 140 relaciones contra nombres y cuatrimestres del mapa, con antecedente estrictamente anterior en todos los casos. ZIP íntegro con seis PDF y manifiesto. `git diff --check` pasó.


## Limpieza posterior del 27 de noviembre de 2026

Las rutas de los lotes en `runtime/` descritas arriba son históricas: sus copias duplicadas se eliminaron después de consolidar los 38 LaTeX en `docs/rag-sources/`. Los manifiestos y auditorías de los lotes completados se conservan en `docs/rag-sources/provenance/`. La compilación vigente se realiza desde esa carpeta de fuentes; los PDF finales están en `runtime/rag-pdfs/`.
