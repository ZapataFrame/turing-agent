# 0006 — Comprobación local de artefactos y mantenimiento manual

Fecha: 2026-11-20. Estado: propuesta técnica desarrollada y comprobada en PR; revisión/integración pendientes. No elige framework ni runtime de backend, que se investigan en M2.

## Contexto y alternativas

Los contratos y el primer corpus necesitan comprobar estructura y referencias antes de implementar RAG. La biblioteca estándar interpreta JSON pero no sus esquemas. La investigación M1-R2 comparó JSON Schema/OpenAPI; la [investigación de validación](../research/m1-artifact-validation.md) compara json, jsonschema y Ajv para esta tarea concreta.

El requisito offline separa atención de actualización, pero no se había elegido un mecanismo de mantenimiento. Un scheduler agregaría complejidad y conexiones sin necesidad de implementar primero una actualización revisable. Mantener fuentes manualmente por versión permite empezar con el control humano requerido.

## Decisión propuesta

- Aislar herramientas de artefactos en `tools/artifact-checks/`, con CPython 3.14.9, uv 0.13.6, jsonschema 4.26.0 y referencing 0.37.0, manifiesto y lockfile. No instalar librerías del futuro backend ni modelos.
- Aplicar JSON Schema 2020-12 y comprobadores de formatos desde un registro local de URN. Rechazar referencias de esquemas no registradas; no resolverlas desde Internet durante una comprobación.
- Comprobar documentos, ejemplos técnicos, referencias de entidades/casos y hashes de capturas cuando estén disponibles. No confundir estas verificaciones con ejecución de sesiones, recuperación, fidelidad semántica o aceptación humana.
- Mantener el primer conjunto público como `review_pending` y preparar casos de desarrollo/reserva antes de ajustar prompts/recuperación. Una validación positiva no activa documentos ni los vuelve vigentes.
- Proponer mantenimiento manual por versión y revisión humana según [procedimiento](../operations/corpus-maintenance.md). No programar automatizaciones ni actualizar durante consultas. La activación y reversión se implementarán después.

## Evidencia y consecuencias

Los comandos exactos y resultados se registran en CONTRIBUTING y el informe de entrega. Preparar el entorno puede necesitar Internet; su comprobación posterior usa `--offline`. La portabilidad a Windows y los efectos reales de audio/cancelación no fueron probados.

La matriz, fuentes/versiones y licencia MIT de jsonschema están en el documento de investigación; las condiciones de paquetes, modelos, voces y avatar siguen siendo distintas de la licencia pendiente del repositorio. El lockfile fija también dependencias transitivas, sin incorporarlas como código fuente.
