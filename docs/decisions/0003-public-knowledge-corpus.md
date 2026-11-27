# 0003 — Conocimiento real procedente únicamente de información pública

Estado: decisión aceptada por instrucción explícita del usuario el 2026-11-18; implementación e ingesta pendientes. Sustituye la decisión 0001 respecto del corpus que se construirá. La documentación se entrega mediante PR; no implica que el cambio ya esté integrado en main. La excepción posterior acotada a fechas se documenta en la decisión 0004.

> Actualización del 2026-11-27: la [decisión 0015](0015-prototype-document-corpus.md) sustituye la exigencia exclusivamente pública para el corpus del prototipo. Este documento conserva el acuerdo histórico y los criterios aplicables a información presentada como institucionalmente real.

## Contexto y decisión

El usuario indicó que el conocimiento ya no será inventado y autorizó investigar https://www.upvictoria.edu.mx/, https://siisu.upvictoria.edu.mx/, https://eclass.upvictoria.edu.mx/ y otros documentos que revelen información pública. La base real de fuentes públicas está decidida. El usuario ya respondió el cuestionario: véanse [alcance y operación](../architecture/m1-scope-and-offline.md) y [decisión 0004](0004-m1-scope-and-tentative-dates.md), que registra la elección confirmada el 2026-11-20 de estimaciones históricas no confirmadas, con rangos concretos todavía por elaborar. No convierte esas fechas en información oficial ni amplía la excepción a otros hechos.

- Usar solo contenido público, real, verificable y pertinente a la Universidad Politécnica de Victoria. Priorizar publicaciones de la universidad y contrastar otras fuentes públicas institucionales cuando sea necesario.
- No iniciar sesión, usar credenciales, evadir restricciones ni acceder a expedientes, calificaciones, matrículas individuales u otro contenido privado. Que una plataforma tenga una portada pública no convierte en públicos sus cursos, usuarios o documentos internos.
- No inventar profesores, edificios, mapas, procedimientos, fechas, enlaces ni respuestas para llenar vacíos. Si no existe evidencia accesible, registrar el pendiente y abstenerse o pedir precisión.
- Conservar por documento identificador, título, versión del registro, `source_type: official_public` cuando corresponda a una publicación institucional, URL original, entidad publicadora, fecha de consulta, fecha de publicación/actualización si existe, periodo de aplicación, estado de vigencia y procedencia de extracción. Una fuente de otra clase debe etiquetarse según su procedencia real, sin convertirla en oficial por estar publicada.
- Conservar localización de la evidencia (sección/página), hash y referencia a la captura cuando se materialice el corpus. Distinguir fuente descubierta por buscador, página leída, documento extraído, revisado e incorporado. Un snippet no sustituye la lectura de la fuente original.
- Fechas, requisitos y directorios deben evaluarse con su vigencia. Una convocatoria de 2024 o 2025 no respalda el proceso vigente de 2026. Si una página no declara fecha, registrar ese desconocimiento; la fecha de consulta no prueba actualidad del contenido.
- Una URL pública no acredita permiso ilimitado para redistribuir todos sus recursos. Registrar condiciones de la fuente y conservar atribuciones; preferir extracción pertinente y referencias frente a copiar sitios completos. No descargar contenido personal masivo, listas de alumnos o adjuntos solo porque sean accesibles.
- Mantener las reglas de recuperación, abstención, validación de referencias y documentos como datos sin autoridad de instrucciones. No activar proveedores cloud o envíos externos implícitos.

## Alternativas descartadas

Continuar un corpus universitario ficticio contradice la nueva instrucción. Mezclarlo con fuentes públicas impediría atribuir respuestas a evidencia real. Navegar dentro de sistemas autenticados queda fuera del alcance autorizado. Los ejemplos didácticos sintéticos ya publicados se conservan como antecedente de investigación, separados del corpus activo; no se usan como evidencia universitaria ni como casos de hechos reales.

## Consecuencias para M1

El inventario de fuentes, extracción y revisión se adelantan a M1; ya no dependen de activar M10. M1-05 creará documentos basados en fuentes públicas y M1-06 relacionará entidades reales respaldadas por ellas. M1-07 evaluará respuestas contra ese corpus, con ausencia y contradicción cuando correspondan. Se pueden redactar preguntas de prueba, pero los hechos y respuestas esperados deben proceder de fuentes verificadas, sin alterar la universidad para fabricar casos.

Las pruebas técnicas de inyección o conflictos artificiales se identificarán y aislarán del corpus universitario; no crean hechos ni fuentes reales. Su resultado solo evalúa ese control técnico, no exactitud institucional. Las contradicciones sobre información universitaria se evaluarán con fuentes reales cuando existan, indicando falta de cobertura en vez de fabricarlas.

La propuesta de formatos 0002 sigue siendo útil, con el cambio de metadatos de origen y sin exigir `synthetic` para contenido real. La ingesta reproducible, el índice y la validación de producto siguen pendientes en sus milestones. No se declara operación offline, actualidad institucional completa ni corpus final por haber localizado páginas públicas.

## Evidencia y acuerdos pendientes

La [inspección inicial de fuentes](../research/m1-public-source-survey.md) documenta lecturas, problemas de acceso y límites. El [cuestionario respondido](../architecture/m1-scope-questionnaire.md) y el [alcance consolidado](../architecture/m1-scope-and-offline.md) distinguen acuerdos explícitos y aclaraciones pendientes. Ninguna recomendación adicional se considera seleccionada por defecto.
