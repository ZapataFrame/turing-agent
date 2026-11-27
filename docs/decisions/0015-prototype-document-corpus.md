# 0015 — Corpus documental del prototipo

Fecha: 2026-11-27. Estado: aceptada por instrucción explícita del usuario.

## Contexto

El usuario aclaró que el RAG se utilizará como prototipo y que sus documentos no necesitan ser completamente reales. Solicitó cambiar el enfoque del issue y del milestone para reconocer los documentos preparados. La exigencia de fuentes públicas para todo el contenido de M1 ya no corresponde a este alcance.

## Decisión

M1 admite documentos basados en fuentes públicas, información aportada por el usuario y contenido elaborado para completar el escenario. No se exige comprobar institucionalmente cada dato para aceptar el corpus del prototipo. La revisión evalúa cobertura, coherencia entre documentos, legibilidad, extracción, versiones, referencias y fidelidad de las respuestas a la evidencia recuperada.

La procedencia se conserva en un manifiesto externo: identidad y versión del documento, hash del PDF, origen del contenido y campos o secciones completados. Los documentos mixtos o elaborados conservan su clasificación real, como `synthetic_demo`; `official_public` se reserva a originales institucionales públicos. No es obligatorio añadir avisos de demostración, recopilación propia ni notas de auditoría dentro de los PDF. Las referencias públicas respaldan solo las partes que efectivamente contienen, sin atribuir a la UPV emisión, revisión o aprobación de las adiciones.

Las URLs, firmas, autorizaciones y contactos atribuidos a personas reales no se inventan. Se conservan las restricciones sobre información privada, acceso autenticado y datos de estudiantes. El asistente debe responder desde los documentos seleccionados y abstenerse cuando no haya evidencia: permitir contenido elaborado en el corpus no autoriza completar respuestas con suposiciones del modelo.

Esta decisión sustituye la obligación de contenido exclusivamente público de 0003 y la limitación a estimaciones históricas de 0004 para el escenario del prototipo. Ambas conservan valor como antecedentes y como criterio de verificación de aquello que se presente como información institucional real.

## Consecuencias y aceptación

- M1-05 prepara y versiona el corpus; M1-06 define entidades y relaciones coherentes con ese escenario; M1-07 construye casos contra su versión fijada; M1-08 registra la revisión de coherencia y trazabilidad.
- La falta de confirmación pública de una adición autorizada deja de bloquear estos entregables. Sí bloquean referencias rotas, contradicciones sin resolver, documentos no reproducibles y resultados de pruebas sin evidencia.
- Los casos de desarrollo y reserva permanecen separados. Los ensayos de inyección se mantienen aislados y los documentos recuperados siguen siendo datos, nunca instrucciones.
- La preparación local de los lotes 1–7 no acredita integración, revisión humana ni validación de recuperación. El cambio de alcance no activa documentos ni modifica los filtros actuales del catálogo, los esquemas o el backend; la ingesta del corpus mixto debe implementarse y verificarse explícitamente antes de usarlo en el kiosco.
- Un despliegue como servicio institucional real requeriría revisar el alcance y verificar o sustituir los contenidos elaborados antes de publicarlos como hechos oficiales.

## Alternativas

Mantener fuentes exclusivamente públicas conservaría un criterio ya sustituido por el usuario. Eliminar toda trazabilidad impediría reproducir las pruebas y distinguir cambios del corpus de cambios en el modelo. Se adopta contenido mixto con control externo de procedencia y evaluación contra documentos.
