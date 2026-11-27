# Lote 6 completado por inferencia temática

El usuario indicó que no encontró los archivos pendientes y autorizó inferir las unidades y temas a partir de las materias y carreras. Se preparó `runtime/completed-batch-six/` como continuación de las copias privadas; la versión anterior incompleta se conserva en `runtime/prepared-batch-six/`.

## Contenido añadido

Administración EFEP, cuarto cuatrimestre: Innovación y Emprendimiento, Estudio de Mercado, Administración de Proyectos I, Fundamentos de Sistemas de Producción y Estudio Técnico y Organizacional. Quinto: Diagnóstico Local y Regional, Estudio Financiero, Administración de Proyectos II y Evaluación Financiera de Proyectos.

Comercio BIS, cuatrimestre 0: Introducción a la Lengua Inglesa, Desarrollo de Competencias Globales, Desarrollo Sostenible y Tutorías BIS. Su contenido prepara el primer cuatrimestre sin desplazar la numeración de estadías ni generar nuevas asignaturas.

Se escribieron unidades y temas, sin objetivos, horas, calificaciones ni prácticas evaluables añadidas. Se conservaron las cinco reutilizaciones y todos los bloques anteriores. Los nueve temarios adicionales de Capital Humano siguen excluidos; se mantienen las materias del mapa EFEP relacionadas con talento humano.

Cobertura prevista por el mapa: 56 asignaturas en cada una de las cinco primeras carreras y 60 en Comercio BIS. El manifiesto externo contiene las trece inferencias, sus textos y procedencia; mantiene `synthetic_demo`, confirmación pública ausente y exclusión del catálogo activo. Las referencias documentales no respaldan los temas generados. Los PDF no llevan etiqueta visible de demostración; las fuentes públicas originales no se modificaron.

## Construcción

`python3 runtime/completed-batch-six/prepare.py` genera las fuentes con el contenido de `inferred-units.json`; `python3 runtime/completed-batch-six/build.py` compila dos veces cada fuente con XeLaTeX, comprueba texto, Open Sans, paginación y desbordamientos horizontales mayores de 10 pt y prepara el ZIP con seis PDF y manifiesto. Resultados y hashes en `build-audit.json`. No se ejecutaron ingesta, embeddings ni activación del RAG operativo.

Resultado: seis compilaciones `OK`, 48 páginas, sin desbordamientos horizontales mayores de 10 pt y con Open Sans y paginación coincidente. Se comprobó cobertura de 340 bloques, coincidencia exacta entre las trece inferencias y los pendientes anteriores, y conservación literal de los 327 bloques previamente incluidos. No quedan materias sin unidades en estas copias del escenario. Se renderizaron a 150 dpi las seis primeras páginas y las páginas donde aparecen las trece materias nuevas y se inspeccionaron visualmente. El ZIP de seis PDF y manifiesto pasó la comprobación de integridad; `git diff --check` pasó.


## Limpieza posterior del 27 de noviembre de 2026

Las rutas de los lotes en `runtime/` descritas arriba son históricas: sus copias duplicadas se eliminaron después de consolidar los 38 LaTeX en `docs/rag-sources/`. Los manifiestos y auditorías de los lotes completados se conservan en `docs/rag-sources/provenance/`. La compilación vigente se realiza desde esa carpeta de fuentes; los PDF finales están en `runtime/rag-pdfs/`.
