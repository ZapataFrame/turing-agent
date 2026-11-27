# M1 — Alcance acordado y requisito offline

> Alcance documental actualizado el 2026-11-27 por la [decisión 0015](../decisions/0015-prototype-document-corpus.md): M1 admite contenido público, aportado y elaborado para el prototipo. Las restricciones exclusivamente públicas descritas a continuación documentan el acuerdo anterior; los requisitos de privacidad y operación offline se conservan.

Fecha inicial: 2026-11-18; aclaraciones del 2026-11-20 registradas. Estado: alcance inicial y requisito offline acordados, con correo público, matrículas excluida y estimaciones históricas permitidas. No existe implementación o validación del producto. Referencias: [cuestionario respondido](m1-scope-questionnaire.md), [política pública 0003](../decisions/0003-public-knowledge-corpus.md) y [excepción acotada 0004](../decisions/0004-m1-scope-and-tentative-dates.md).

## Audiencia y alcance por etapas

Audiencia: estudiantes como prioridad, incluyendo también aspirantes y visitantes. El alcance inicial con evidencia pública es carreras, admisión y contacto institucional. El usuario quiere posteriormente trámites, servicios, contactos y orientación de campus más completos, además de otras funciones por especificar. La escasez de información pública limita la cobertura; no autoriza inventar el resto de la universidad.

| Área | Primer incremento acordado | Límite o pendiente |
| --- | --- | --- |
| Carreras | Información pública de programas verificables | No deducir oferta vigente a partir de categorías antiguas de Eclass. |
| Admisión | Orientación respaldada y referencias públicas | Fechas oficiales deben conservar periodo y fuente; fechas tentativas tienen tratamiento separado. |
| Contacto y directorio mínimo | Nombre, cargo, carrera y correo institucional cuando estén publicados públicamente | Acceso público sin verificar identidad estudiantil; no inventar adscripción ni contactos. |
| Plataformas | Enlace a SIISU/Eclass, finalidad y explicación de uso publicada | Sin acceso a cuentas ni ejecución de trámites; pasos no documentados quedan pendientes. |
| Ubicación | Dirección general del campus y enlaces públicos | No se exige plano interno en el primer incremento; ubicación exacta del kiosco sigue sin confirmar. |
| Matrículas | Excluida por indicación explícita del usuario el 2026-11-20 | No consultar ni recopilar matrículas individuales. |
| Trámites/servicios adicionales y mapa interior | Objetivo de ampliación | Requieren fuentes y tareas concretas, no se consideran cubiertos por el corpus inicial. |

Preguntas fuera del alcance o sin evidencia: aclarar o abstenerse. La respuesta debe distinguir hechos publicados de estimaciones históricas no confirmadas; nunca completar con conocimiento supuesto del modelo.

## Preparación, atención y mantenimiento

| Fase/función | Requisito acordado | Verificación futura |
| --- | --- | --- |
| Preparación | Se permite conexión para instalar y descargar componentes, modelos y recursos autorizados | Inventario de versiones, licencias y recursos completos. |
| Atención por texto y recuperación | Funcionar con corpus e índice locales, sin necesitar Internet | Arranque y consulta sin conexión en hardware real. |
| Voz | Captura, STT, TTS y reproducción locales | Ensayo integral de español, ruido y cancelación sin red. |
| Avatar | LivLiv y recursos locales durante atención | Revisar dependencias y carga real sin Internet; todavía no garantizado. |
| Mapa | Usar recurso local si se dispone de uno verificable | Actualmente solo dirección y referencias públicas; no fabricar un plano para satisfacer offline. |
| Enlaces externos | Puede mostrarse el enlace/referencia local, pero abrir el sitio requiere conexión | Avisar necesidad de Internet y mantener consulta local utilizable si falla la apertura. |
| Mantenimiento | Conexión permitida para actualizar recursos y fuentes | Versionar cambios y reconstruir/evaluar el índice cuando corresponda. Procedimiento manual por versión y rol mantenedor/revisor propuestos en corpus-maintenance; implementación pendiente. |

El requisito no activa proveedores cloud, envíos externos implícitos ni búsqueda web durante la conversación. Una consulta no debe depender de descargar documentos o modelos al atender a una persona. Actualizar y abrir enlaces se distinguen de realizar inferencia local. No conservar audio o conversaciones por defecto.

## Fechas tentativas y actualización

El 2026-11-20 el usuario aceptó información de estimaciones. Se adopta la opción de estimaciones basadas en convocatorias históricas públicas verificadas, con método documentado, referencias y aviso de fecha tentativa/no confirmada. Los rangos concretos requieren investigación y revisión en la preparación del corpus; no se inventan valores para rellenarlos.

Una fecha histórica describe su convocatoria y periodo originales; una estimación se identifica como no confirmada y conserva los antecedentes de los que deriva. No atribuir una ventana estimada a una convocatoria oficial ni etiquetarla como `official_public`. No se eligió la modalidad de fechas ficticias de demostración. Pedir fechas tentativas no equivale a decidir cuándo se revisan las fuentes: el procedimiento inicial propuesto de revisión manual por versión está en [mantenimiento](../operations/corpus-maintenance.md); no se activa automatización.

## Estado de issues y próximos pasos

- M1-01 / #3: respuestas y aclaraciones registradas; matrículas excluida, correos institucionales públicos sin verificación estudiantil y estimaciones históricas permitidas. Entrega preparada para revisión e integración mediante PR #13.
- M1-02 / #4: requisito de atención local confirmado y fases descritas. Su implementación y pruebas pertenecen a etapas posteriores; el [mantenimiento manual por versión](../operations/corpus-maintenance.md) completa la propuesta operativa; su implementación y aceptación siguen pendientes, sin actualización automática.
- M1-03/M1-04: concretar contratos sobre el alcance definido, distinguiendo procedencia y estados de sesión. Incluir el carácter público del correo y la separación entre evidencia oficial y estimaciones; los rangos estimados se elaborarán con fuentes y método.
- M1-05–M1-08: preparar corpus, relaciones, casos y revisión con hechos públicos, sin fabricar información para rellenar categorías pendientes.
