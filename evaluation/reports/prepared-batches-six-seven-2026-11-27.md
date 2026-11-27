# Preparación de lotes 6 y 7

El usuario pidió únicamente unidades y temas, autorizó reutilizar temarios de asignaturas repetidas entre carreras, excluyó los nueve temarios adicionales de Capital Humano y anunció que buscaría los archivos aún ausentes. Para identidad pidió conservar misión, visión, valores y calidad y añadir orientación para consultas, solicitudes y quejas.

## Lote 6

Se prepararon seis copias en `runtime/prepared-batch-six/`, reconstruidas en el orden del mapa 2024 elegido para cada carrera. Se retiraron objetivos de aprendizaje, prácticas, evaluación y los metadatos de clave/horas del encabezado de cada materia. Se conservaron las unidades y temas disponibles; no se generaron temas para asignaturas pendientes.

Reutilizaciones: Ética Profesional, Cálculo de Varias Variables y Dibujo para Ingeniería para IMA; Física para ISA; Comunicación y Habilidades Digitales para LA. El origen de esas cinco es el catálogo de Mecatrónica; la autorización de reutilización no acredita equivalencia oficial. Se conservaron referencias de los programas de origen y un registro por materia en `manifest.json`.

Cobertura: IM, TI, IMA e ISA, 56 de 56; LA EFEP, 47 de 56; LCIA BIS, 56 de 60. Las nueve materias adicionales de Capital Humano no se incluyeron; las materias de talento/capital humano presentes en el mapa EFEP sí se conservaron. Quedan 13 temarios, detallados en `files-to-find.md`. No hay bloques de relleno o falsos temarios para esas materias en los PDF.

## Lote 7

Se preparó la copia 20 en `runtime/completed-batch-seven/`. Misión, visión, política y valores se conservan del documento base. Se añadió orientación de canalización y seguimiento: consultas generales, información pública, privacidad, quejas de atención, ética y Contraloría Social. Se reutilizan enlaces y contactos existentes; no se inventaron plazos legales ni se atribuye verificación jurídica a la redacción añadida.

## Construcción y alcance

Comandos: `python3 runtime/prepared-batch-six/build.py` y `python3 runtime/completed-batch-seven/build.py`. Dos pasadas XeLaTeX por documento, con auditoría de fuente, texto, paginación y desbordamientos. Resultados y hashes en los respectivos `build-audit.json`. Los manifiestos externos mantienen el carácter privado de la colección, sin etiquetas visibles en PDF y sin activación del RAG operativo. No se modificaron las fuentes públicas originales ni se accedió a cuentas o expedientes de estudiantes.

Resultado: siete compilaciones `OK` (seis catálogos, 46 páginas; identidad, cuatro páginas), con Open Sans, paginación consistente y ningún desbordamiento horizontal mayor de 10 pt. Se renderizaron a 150 dpi y se inspeccionaron primera y última página de los seis catálogos y las cuatro páginas de identidad. Se comprobaron cobertura sin duplicados, trece pendientes, cinco reutilizaciones, ausencia de objetivos y conservación literal de misión, visión, política y valores. Ambos ZIP pasaron la comprobación de integridad. `git diff --check` pasó.


## Limpieza posterior del 27 de noviembre de 2026

Las rutas de los lotes en `runtime/` descritas arriba son históricas: sus copias duplicadas se eliminaron después de consolidar los 38 LaTeX en `docs/rag-sources/`. Los manifiestos y auditorías de los lotes completados se conservan en `docs/rag-sources/provenance/`. La compilación vigente se realiza desde esa carpeta de fuentes; los PDF finales están en `runtime/rag-pdfs/`.
