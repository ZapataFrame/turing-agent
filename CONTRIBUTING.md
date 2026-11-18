# Contribuir

## Antes de cambiar código

Leer [AGENTS.md](AGENTS.md) y [ROADMAP.md](ROADMAP.md). El repositorio contiene un esqueleto; todavía no tiene dependencias, comandos de aplicación ni suite de pruebas. No añadir instrucciones de ejecución que no hayan sido verificadas.

Revisar `git status` y el diff antes de editar. Trabajar en cambios pequeños con un objetivo concreto. No sobrescribir cambios ajenos ni incluir archivos ajenos al objetivo.

## Organización

- Interfaz y adaptación de LivLiv en `apps/kiosk/`.
- API, sesión, RAG y voz en `apps/backend/`.
- Preparación de documentos en `ingestion/`; instrucciones del LLM en `prompts/`.
- Casos y corpus sintéticos pequeños en `evaluation/datasets/`.
- Documentar decisiones con contexto, alternativas, motivo y consecuencias en `docs/decisions/`.
- Documentar arranque y recuperación en `docs/operations/` cuando existan procedimientos reales.

## Corpus de prototipo

El conocimiento sintético está autorizado. Debe ser consistente, versionado y distinguible de datos oficiales. Consultar la [política](docs/decisions/0001-synthetic-corpus.md). Los ejemplos no deben atribuir datos personales inventados a individuos reales. Mantener casos de abstención: el modelo no debe completar vacíos con invenciones.

## Dependencias y configuración

Cada milestone debe comenzar con investigación documentada en `docs/research/`: conceptos fundamentales, entradas/salidas y papel en el sistema, alternativas de herramientas o tecnologías, fuentes primarias, versiones, licencias y criterios de comparación. Usar el formato y las tareas del [roadmap](ROADMAP.md); registrar la decisión antes de introducir dependencias permanentes y separar lo investigado de lo implementado y validado.

Al introducir un runtime, definir su versión compatible, manifiesto y lockfile correspondiente. Justificar servicios adicionales y comprobar las licencias de código, personajes, modelos y voces por separado. Documentar las variables de entorno con valores de ejemplo; nunca publicar secretos. `.env.example` se puede versionar.

No instalar skills ni activar integraciones externas como parte incidental de un cambio. La selección de una skill no la convierte en dependencia del producto.

## Verificación

Las pruebas deben cubrir comportamiento y riesgos concretos. Priorizar recuperación y citas, abstención, cancelación, limpieza de sesiones y recuperación ante fallos. Registrar comandos ejecutados y sus resultados. Las evaluaciones deben indicar corpus, modelo, configuración, hardware y limitaciones.

Los controles visuales y de audio requieren revisión en navegador y hardware apropiado. Una prueba automatizada no acredita aceptación humana. Actualizar aquí los comandos exactos cuando existan herramientas ejecutables.

## Git y entregas

Conservar `.gitkeep` solo en directorios vacíos. Usar `runtime/` para modelos, índices, cachés, audios y salidas temporales. Revisar con `git check-ignore -v RUTA` si una regla excluye un archivo necesario. Los informes de evaluación seleccionados no se ignoran globalmente.

Antes de proponer un commit, revisar el diff y confirmar que no incluye datos privados, artefactos voluminosos o resultados que no puedan justificarse. Los commits, cuando se soliciten, usarán Conventional Commits. No publicar ni desplegar como consecuencia automática de una contribución.

La licencia general del proyecto está pendiente; no copiar una licencia de una dependencia como si cubriera este repositorio.
