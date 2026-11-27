# Lote 2 completo para pruebas privadas

Se prepararon ocho copias de las fichas 03a–03h en `runtime/completed-batch-two/`, siguiendo el alcance privado de pruebas establecido para el lote 1. No llevan etiqueta visible de demostración; el manifiesto externo clasifica la colección como `synthetic_demo`, fuera del catálogo activo, con hashes de las fuentes base y secciones generadas. Los enlaces documentales de contexto no respaldan los campos añadidos.

## Cobertura

- Mecatrónica: modalidad tradicional, presencial y matutina; atención, cubículos y asesorías docentes.
- TI e Innovación Digital: modalidad y turno; campo laboral y puestos de desempeño.
- Manufactura Avanzada: modalidad tradicional, turno y organización de prácticas.
- Sistemas Automotrices: modalidad y turno; alcance, duración y organización de entrevista de ingreso.
- Administración: denominación unificada para nuevo ingreso y antecedente histórico; modalidad y turno; contacto del docente mediante la Dirección ya documentada, sin inventar una dirección personal.
- Comercio Internacional y Aduanas: única carrera BIS, presencial matutina; propedéutico integrado a los once cuatrimestres de duración total.
- Maestría: continuidad de la estructura de seis cuatrimestres y 106 créditos; catálogo de optativas, campo laboral, escenario de reconocimiento y apoyos e ingreso 2027.
- Doctorado: nueve cuatrimestres y 180 créditos con distribución de veinte por periodo, tiempo completo, campo laboral y núcleo académico de cuatro personajes sintéticos. Su condición se registra en el manifiesto y no se les asignan correos o identidades reales.

## Construcción y límites

Comando: `python3 runtime/completed-batch-two/build.py`. Ejecuta dos pasadas XeLaTeX y comprueba texto, fuente Open Sans, paginación y desbordamientos horizontales mayores de 10 pt. Resultados y hashes en `runtime/completed-batch-two/build-audit.json`. Los PDF, las fuentes y el ZIP están en la misma colección; el ZIP incluye los ocho PDF y el manifiesto externo.

La revisión visual utiliza páginas rasterizadas a 150 dpi. Las estructuras de créditos y la duración BIS se comprobaron para el escenario, sin atribuirles validación pública. No se consultaron fuentes externas para presentar los valores generados como verificados ni se ejecutaron ingesta, embeddings o activación del catálogo operativo. Las fuentes públicas originales se conservan.

Resultado: ocho compilaciones `OK`, 31 páginas; sin desbordamientos mayores de 10 pt, con paginación consistente y Open Sans. Se inspeccionaron las primeras páginas con sus tablas, las páginas finales y las páginas interiores que contienen los nuevos bloques. Se comprobó el total de 180 créditos del doctorado y la integridad del ZIP de ocho PDF más manifiesto. `git diff --check` pasó.


## Limpieza posterior del 27 de noviembre de 2026

Las rutas de los lotes en `runtime/` descritas arriba son históricas: sus copias duplicadas se eliminaron después de consolidar los 38 LaTeX en `docs/rag-sources/`. Los manifiestos y auditorías de los lotes completados se conservan en `docs/rag-sources/provenance/`. La compilación vigente se realiza desde esa carpeta de fuentes; los PDF finales están en `runtime/rag-pdfs/`.
