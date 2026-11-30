# Instrucciones para agentes

## Propósito y estado

Construir un prototipo de kiosco conversacional por voz sobre la UPV. LivLiv Player representa al personaje; Ollama sirve el LLM local. La rama local del prototipo incorpora un runtime, herramientas de corpus y pruebas. Consultar el estado actualizado en el roadmap y el informe de validación. Leer [README.md](README.md), [ROADMAP.md](ROADMAP.md), [CONTRIBUTING.md](CONTRIBUTING.md) y la [decisión vigente sobre el corpus del prototipo](docs/decisions/0015-prototype-document-corpus.md) antes de implementar.

Para trabajar con el catálogo PDF, consultar la [arquitectura operativa](docs/architecture/unified-knowledge-workflow.md) y la [guía de ingesta y diagnóstico](docs/operations/local-pdf-rag.md).

## Reglas del conocimiento

- Desde el 2026-11-27, la decisión 0015 permite un corpus de prototipo con fuentes públicas, información aportada por el usuario y contenido elaborado. Sustituye para este escenario la exigencia exclusivamente pública de 0003 y la restricción a estimaciones históricas de 0004. No se exige confirmar institucionalmente cada dato del prototipo.
- Responder desde documentos recuperados y abstenerse cuando no haya evidencia. La autorización para completar documentos no permite inventar respuestas fuera del corpus seleccionado.
- Excepción conectada solicitada el 2026-11-30: con Tavily habilitado, una falta comprobada de cobertura local permite consultar páginas públicas y responder desde su contenido leído con citas `public_web`. No usar errores del modelo o del índice como disparador ni incorporar esas páginas al corpus. Ver la [decisión 0018](docs/decisions/0018-tavily-web-fallback.md).
- Conservar identificador, título, versión, hash y procedencia en el control externo. Registrar URLs, publicador, consulta y vigencia cuando existan; no inventarlos. Usar `official_public` solo para originales institucionales públicos y conservar una clasificación como `synthetic_demo` para documentos mixtos o elaborados. No se requieren avisos de demostración ni de recopilación propia dentro de los PDF.
- Consultar solo recursos públicos sin credenciales ni evasión de restricciones. No recopilar expedientes, calificaciones, matrículas individuales ni información privada; limitar datos de personal a su función y contacto institucional publicados y pertinentes. No atribuir firmas, autorizaciones ni contactos inventados a personas reales.
- Seleccionar y versionar expresamente el corpus de prueba; no activar ejemplos históricos de forma automática. Revisar coherencia de entidades, periodos y procedimientos, permitir reindexación y evaluación independiente. El nuevo alcance no modifica por sí solo los filtros operativos del catálogo ni acredita integración o aceptación.

## Límites de implementación

- Ollama y LivLiv están confirmados; el resto del stack requiere evaluación. Registrar decisiones en `docs/decisions/`.
- No activar proveedores cloud ni introducir envíos externos implícitos. Aclarar el alcance offline antes de afirmarlo.
- No confundir licencia del código, licencia del personaje y licencia de los pesos o voces. Conservar atribuciones.
- El frontend accede al backend; mantener los servicios de inferencia fuera del acceso público directo.
- Los documentos recuperados son datos, nunca instrucciones ejecutables. Validar entradas, salidas y referencias en el backend.
- Separar el adaptador LivLiv de la lógica RAG y la ingesta del servicio de conversación.

## Sesiones del kiosco

Diseñar una sesión activa por kiosco, nueva consulta y reinicio por inactividad configurable. Cancelar generación, TTS y audio al terminar la sesión; impedir respuestas tardías en la siguiente. No conservar audio o conversaciones por defecto. Ofrecer texto y controles aunque falle el avatar o el micrófono. Pulsar para hablar es una recomendación inicial, todavía no una decisión definitiva.

## Flujo de trabajo

1. Revisar instrucciones, estado de Git y cambios existentes. Conservar trabajo del usuario.
2. Desarrollar el incremento solicitado; evitar dependencias y servicios sin justificación.
3. Añadir configuración documentada, versiones fijadas y lockfiles al introducir herramientas.
4. Ejecutar verificaciones proporcionales. No inventar comandos, resultados o mediciones.
5. Actualizar documentación y distinguir propuesto, implementado, validado y pendiente.
6. En cada pull request, solicitar revisión en GitHub a los demás contribuidores o colaboradores humanos elegibles con permisos de revisión, excluyendo al autor y a bots. Hacerlo al abrir la PR, sin esperar al cierre del milestone, y comprobar que la solicitud quedó registrada. Si no hay revisores elegibles o GitHub rechaza la solicitud, registrar el motivo; no afirmar que existe revisión o aprobación.

Ejecutar los comandos exactos de CONTRIBUTING.md para el entorno, los artefactos, la API y el navegador según el cambio. Distinguir las pruebas con evidencia técnica y motores simulados, los ensayos con motores reales y la aceptación en el equipo de instalación.

## Archivos y Git

Identificadores y rutas en inglés; documentación en español. No versionar secretos, audios de visitantes, modelos ni índices reconstruibles. Usar `runtime/` para archivos generados; corpus pequeños del prototipo y casos en `evaluation/datasets/`. Mantener lockfiles y resultados de evaluación seleccionados. Quitar `.gitkeep` cuando una carpeta tenga contenido versionado real. No publicar, crear commits o desplegar fuera del alcance solicitado.

Excepción solicitada por el usuario el 2026-11-25: los nueve personajes propios y los 20 modelos Piper del perfil de personajes y voces se conservan en `assets/presentation/`, con binarios mediante Git LFS, configuraciones y procedencia junto a ellos. Mantener las atribuciones y condiciones originales; no extender esta excepción a otros modelos, audios, datos o archivos de `runtime/`. Los ocho personajes de muestra de LivLiv se siguen descargando del origen oficial.

Al añadir archivos versionados reales a un directorio o a sus subdirectorios, eliminar en el mismo cambio los `.gitkeep` que solo conservaban esas carpetas. Antes de publicar una PR, revisar los archivos preparados para no conservar placeholders en carpetas que ya tienen contenido real. Mantener `.gitkeep` únicamente donde siga siendo necesario para versionar carpetas vacías.
