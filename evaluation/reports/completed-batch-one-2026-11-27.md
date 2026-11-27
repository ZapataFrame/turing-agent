# Lote 1 completo para pruebas privadas

Se prepararon cinco copias de los documentos 01, 02, 05, 06 y 13 en `runtime/completed-batch-one/`, conforme a la aclaración del usuario de que no tendrán uso real. Los PDF no llevan una etiqueta visible de demostración. El manifiesto externo clasifica la colección como `synthetic_demo`, con catálogo activo deshabilitado, hashes de las fuentes base y relación de secciones generadas. Las referencias de contexto no se presentan como respaldo de los campos añadidos. No se modificaron las fuentes públicas para dar por verificados esos campos.

Se completaron requisitos de preinscripción, calendario de admisión e inducción 2027, incidencias y reinscripción enero–abril 2027, fechas límite de trámites, pago de locker y recargos, aclaraciones y devoluciones, criterios de recuperación, duración máxima de estudios, bajas y revisión de calificaciones. La configuración pedida es Comercio Internacional y Aduanas en BIS; las demás carreras tradicionales, presenciales y matutinas. Se retiró de la copia 02 la enumeración histórica de grupos de inmersión; el original permanece conservado.

Construcción: `python3 runtime/completed-batch-one/build.py`, con dos pasadas XeLaTeX por documento y recursos de la plantilla compartida. Cinco resultados `OK`: 25 páginas, Open Sans presente, etiquetas de paginación coincidentes y ningún desbordamiento horizontal mayor de 10 pt. El detalle y los hashes finales se guardan en `runtime/completed-batch-one/build-audit.json`. La revisión visual usa las páginas renderizadas a 150 dpi en `runtime/completed-batch-one/review/`.

Las fechas de ingreso 2027 coinciden entre admisión y calendario; la reinscripción enero–abril 2027 utiliza el periodo del 14 al 18 de diciembre de 2026 y el inicio del 6 de enero de 2027. Los importes existentes se conservaron y las condiciones añadidas son parte del escenario sintético. No se ejecutaron ingesta, embeddings ni consultas con motores reales y no se activó la colección en el RAG operativo.


## Limpieza posterior del 27 de noviembre de 2026

Las rutas de los lotes en `runtime/` descritas arriba son históricas: sus copias duplicadas se eliminaron después de consolidar los 38 LaTeX en `docs/rag-sources/`. Los manifiestos y auditorías de los lotes completados se conservan en `docs/rag-sources/provenance/`. La compilación vigente se realiza desde esa carpeta de fuentes; los PDF finales están en `runtime/rag-pdfs/`.
