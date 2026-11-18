# M1 — Alcance acordado y requisito offline

Fecha: 2026-11-18. Estado: respuestas del usuario registradas; alcance definido parcialmente y requisito offline acordado. No existe implementación o validación del producto. Referencias: [cuestionario respondido](m1-scope-questionnaire.md), [política pública 0003](../decisions/0003-public-knowledge-corpus.md) y [excepción acotada 0004](../decisions/0004-m1-scope-and-tentative-dates.md).

## Audiencia y alcance por etapas

Audiencia: estudiantes como prioridad, incluyendo también aspirantes y visitantes. El alcance inicial con evidencia pública es carreras, admisión y contacto institucional. El usuario quiere posteriormente trámites, servicios, contactos y orientación de campus más completos, además de otras funciones por especificar. La escasez de información pública limita la cobertura; no autoriza inventar el resto de la universidad.

| Área | Primer incremento acordado | Límite o pendiente |
| --- | --- | --- |
| Carreras | Información pública de programas verificables | No deducir oferta vigente a partir de categorías antiguas de Eclass. |
| Admisión | Orientación respaldada y referencias públicas | Fechas oficiales deben conservar periodo y fuente; fechas tentativas tienen tratamiento separado. |
| Contacto y directorio mínimo | Nombre, cargo y carrera cuando consten públicamente | No inventar adscripción; condición de exposición del correo pendiente de aclaración. |
| Plataformas | Enlace a SIISU/Eclass, finalidad y explicación de uso publicada | Sin acceso a cuentas ni ejecución de trámites; pasos no documentados quedan pendientes. |
| Ubicación | Dirección general del campus y enlaces públicos | No se exige plano interno en el primer incremento; ubicación exacta del kiosco sigue sin confirmar. |
| Matrículas | Necesidad pendiente de definición; no habilitada mientras se aclara | El usuario no entendió el término; no se interpreta como exclusión definitiva y no se consultan identificadores privados. |
| Trámites/servicios adicionales y mapa interior | Objetivo de ampliación | Requieren fuentes y tareas concretas, no se consideran cubiertos por el corpus inicial. |

Preguntas fuera del alcance o sin evidencia: aclarar o abstenerse. La respuesta debe distinguir hechos publicados, estimación o simulación cuando se defina la excepción; nunca completar con conocimiento supuesto del modelo.

## Preparación, atención y mantenimiento

| Fase/función | Requisito acordado | Verificación futura |
| --- | --- | --- |
| Preparación | Se permite conexión para instalar y descargar componentes, modelos y recursos autorizados | Inventario de versiones, licencias y recursos completos. |
| Atención por texto y recuperación | Funcionar con corpus e índice locales, sin necesitar Internet | Arranque y consulta sin conexión en hardware real. |
| Voz | Captura, STT, TTS y reproducción locales | Ensayo integral de español, ruido y cancelación sin red. |
| Avatar | LivLiv y recursos locales durante atención | Revisar dependencias y carga real sin Internet; todavía no garantizado. |
| Mapa | Usar recurso local si se dispone de uno verificable | Actualmente solo dirección y referencias públicas; no fabricar un plano para satisfacer offline. |
| Enlaces externos | Puede mostrarse el enlace/referencia local, pero abrir el sitio requiere conexión | Avisar necesidad de Internet y mantener consulta local utilizable si falla la apertura. |
| Mantenimiento | Conexión permitida para actualizar recursos y fuentes | Versionar cambios y reconstruir/evaluar el índice cuando corresponda. Frecuencia, responsable y procedimiento quedan pendientes. |

El requisito no activa proveedores cloud, envíos externos implícitos ni búsqueda web durante la conversación. Una consulta no debe depender de descargar documentos o modelos al atender a una persona. Actualizar y abrir enlaces se distinguen de realizar inferencia local. No conservar audio o conversaciones por defecto.

## Fechas tentativas y actualización

El usuario propuso rangos fijos tentativos tomando años anteriores y permitió datos inventados para este punto. Se conserva esa autorización limitada en la decisión 0004, pero no se ha elegido entre estimación fundamentada y demostración simulada, ni se fijaron rangos. Hasta aclararlo no se añaden fechas tentativas al corpus.

Una fecha histórica describe su convocatoria y periodo originales; una estimación se identifica como no confirmada; una simulación se identifica como demostración. No atribuir ninguna de las dos últimas a una convocatoria oficial. Pedir fechas tentativas no equivale a decidir cuándo se revisan las fuentes: el calendario de actualización permanece pendiente.

## Estado de issues y próximos pasos

- M1-01 / #3: respuestas registradas y alcance inicial documentado; queda aclarar tratamiento del correo y fechas tentativas. Las áreas acordadas pueden avanzar sin esas dos funciones.
- M1-02 / #4: requisito de atención local confirmado y fases descritas. Su implementación y pruebas pertenecen a etapas posteriores; falta concretar la política de mantenimiento, sin afirmar que existe actualización automática.
- M1-03/M1-04: concretar contratos sobre el alcance definido, distinguiendo procedencia y estados de sesión. Correo y fechas no resueltos no se habilitan implícitamente.
- M1-05–M1-08: preparar corpus, relaciones, casos y revisión con hechos públicos, sin fabricar información para rellenar categorías pendientes.
