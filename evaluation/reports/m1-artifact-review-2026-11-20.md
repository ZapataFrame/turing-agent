# M1 — Revisión técnica de contratos y primer conjunto público

Fecha: 2026-11-20. Estado: entrega preparada para revisión mediante PR; no cierre de M1 ni aceptación humana/institucional. La PR #13 fue fusionada por instrucción explícita del usuario, commit `fddbcf3207f353e2b34bb4522df6846521527043`, y cerró #3. Se conserva esta evidencia de integración; las nuevas tareas permanecen pendientes de su propia PR.

## Últimos cambios y acciones

- Nueve esquemas JSON Schema 2020-12 para sesión, comandos, consulta, respuesta, citas, acciones y errores, con 31 ejemplos técnicos positivos/negativos.
- Máquina de estados, nueva consulta limpia, cancelación, época de generación, reintentos y expiración especificados. Defaults iniciales son propuestas, no resultados medidos.
- Procedimiento propuesto de mantenimiento manual por versión para separar preparación, atención y actualización sin automatizaciones ni consultas web implícitas.
- Cuatro resúmenes públicos y ocho entidades con procedencia, vigencia y hashes locales; todos `review_pending`. Oferta/admisión histórica de 2025 se distingue de vigencia actual desconocida.
- Ocho casos de desarrollo y cuatro reservados preparados antes de ajustar recuperación/prompts. No se ejecutó una evaluación de respuestas del modelo.
- Herramientas de artefactos separadas del backend: CPython 3.14.9, uv 0.13.6, jsonschema 4.26.0, referencing 0.37.0 y transitivas fijadas en uv.lock.

## Verificación ejecutada

Desde la raíz y con el entorno preparado según CONTRIBUTING:

```bash
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python scripts/check_m1_artifacts.py --check-captures
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python -m unittest discover -s tests/unit -p 'test_*.py'
git diff --check
```

Resultado del comprobador: nueve esquemas, 31 casos de contrato coincidentes con su resultado estructural esperado; cuatro documentos, ocho entidades y 12 casos públicos con referencias comprobadas; cuatro hashes de capturas locales coincidentes. Resultado de regresión: cuatro pruebas aprobadas, con subcasos para ambas particiones y restricciones de casos respondidos. Verificación de diff sin errores de espacio.

Los hashes prueban coincidencia de los archivos locales, no veracidad o aprobación institucional. Tres capturas son HTML original; la de admisión es un resumen de lectura con herramienta web identificado como tal. Un clon no contiene runtime y no puede declarar comprobados esos cuatro hashes sin disponer de las capturas. Los esquemas usan solo un registro local, sin descargar referencias al validar.

## Hallazgos y correcciones

La revisión con subagente reprodujo que podían pasar conjuntos vacíos de entidades/particiones y casos respondidos sin evidencia esperada. Se corrigieron rechazo de vacíos por partición, requisitos de referencias/hechos para `answered` y se añadieron pruebas de regresión. Se comprobó también que una versión de documento incorrecta en una relación se rechaza.

No se encontraron bloqueos adicionales en los contratos al revisar el alcance, pero esa revisión técnica no sustituye una revisión de contribuidores ni demuestra cancelación real, aislamiento concurrente, fidelidad de respuestas o limpieza de audio.

## Comparaciones y límites

La biblioteca estándar interpreta JSON; jsonschema/referencing valida estructura y resolución local; Ajv queda como alternativa sin introducir otro runtime. La decisión no selecciona FastAPI, Vite/React, un framework RAG ni modelos. Las alternativas, fundamentos, fuentes y licencias están en las investigaciones de M1 y decisiones 0005/0006.

Las fechas históricas no permiten calcular por sí solas una ventana futura. No se prepararon estimaciones concretas, profesores, plano interior, edificios o rutas por falta de evidencia suficiente. Los errores TLS y la respuesta CAPTCHA de una lectura se conservaron como límites; no se desactivó validación ni se superó la restricción.

## Estado por tarea

| Tarea | Resultado de esta entrega | Estado |
| --- | --- | --- |
| M1-01 / #3 | Acuerdos de alcance de PR #13 | Integrado; issue cerrada por merge. |
| M1-02 / #4 | Requisito offline ya acordado y mantenimiento manual especificado | Preparado para revisión/integración; no operación offline validada. |
| M1-03 / #5 | Contratos de consulta/respuesta, límites, errores y ejemplos | Preparado para revisión/integración; no API ejecutable. |
| M1-04 / #6 | Citas, estimaciones, sesión y cancelación | Preparado para revisión/integración; no motores/audio ejecutados. |
| M1-05 / #7 | Cuatro documentos públicos con procedencia | Parcial; faltan fuentes/cobertura vigente y revisión. |
| M1-06 / #8 | Ocho entidades respaldadas | Parcial; sin directorio de profesores ni mapa interior comprobados. |
| M1-07 / #9 | 12 casos separados desarrollo/reserva | Parcial; revisión humana y cobertura vigente pendientes, sin contradicción real documentada. |
| M1-08 / #10 | Revisión técnica y comprobaciones reproducibles | Parcial; aceptación/revisión humana de corpus pendiente. |

## Lo que falta por hacer

Revisar las propuestas con contribuidores, integrar sus PR, completar fuentes públicas pertinentes/actuales y el directorio solicitado cuando se pueda verificar; elaborar estimaciones solo con antecedentes suficientes; revisar corpus/casos y registrar aceptación humana. Después implementar ingesta, recuperación y conversación en los milestones correspondientes y validar hardware, voz, avatar y arranque sin Internet.

No hace falta repetir las aclaraciones ya resueltas de matrículas/correos/modalidad de estimaciones. Los pendientes actuales son evidencia y revisión de las entregas, no autorización para inventar información. M1 permanece abierto.
