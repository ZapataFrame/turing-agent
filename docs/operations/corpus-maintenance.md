# Mantenimiento manual del corpus y funcionamiento offline

Fecha: 2026-11-20. Estado: procedimiento inicial propuesto en PR para implementar; no existe ingesta ni servicio operativo. Completa la especificación de preparación/atención/mantenimiento de M1-02, sin afirmar validación offline.

## Responsabilidad y momento de revisión

El rol mantenedor del repositorio prepara la actualización y una persona revisora valida contenido/vigencia antes de activar una versión. No se asigna una obligación a un colaborador particular ni se presupone aceptación institucional.

El procedimiento inicial es manual, por versión. Revisar fuentes al preparar cada nueva versión, antes de publicar información de un nuevo periodo de admisión y cuando se reporte un cambio o enlace roto. No se activa revisión diaria/semanal, scheduler ni descarga desde una conversación. Este es un criterio técnico inicial de la entrega, no una frecuencia que el usuario haya elegido en el cuestionario.

## Preparación y revisión

1. Consultar únicamente fuentes públicas con TLS verificado, sin credenciales. Registrar acceso, URL final, publicación/actualización y periodo. Un timeout, CAPTCHA o falla de certificado queda como límite de esa lectura; no se evade ni se sustituye con datos inventados.
2. Conservar captura local en runtime con tipo explícito: bytes originales o extracto/resumen de herramienta. Un hash de resumen no equivale al del servidor. Mantener atribución y condiciones de publicación.
3. Preparar documento nuevo o nueva versión, con metadatos y cambios revisables. Mantener históricos como históricos y conservar `unknown` cuando no haya confirmación de vigencia.
4. Validar estructura, IDs, referencias y hashes disponibles con las herramientas documentadas en CONTRIBUTING. La persona revisora compara además los hechos con fuentes; estas comprobaciones no bastan para aceptar fidelidad semántica.
5. Mantener documentos `review_pending` fuera del conjunto activo. La activación requiere revisión registrada y versión del corpus. No cambiar ese estado automáticamente por pasar validadores.
6. Al implementar ingesta en M3, reconstruir el índice para la versión nueva, ejecutar casos de referencia y sustituir el conjunto activo de manera controlada. Conservar versión anterior para reversión, sin mezclar dos corpus durante una solicitud.

No existen todavía comandos de activación/reconstrucción: deben implementarse y comprobarse en M3/M8 antes de documentarlos como ejecutables.

## Atención y fallos de actualización

La atención usa exclusivamente la versión local activa de documentos/índice/modelos/recursos preparada antes del arranque. Una solicitud no actualiza fuentes ni descarga modelos. Mostrar una referencia no exige visitar su URL; abrir un enlace externo sí requiere Internet y se informa esa dependencia sin bloquear el texto local.

Si la actualización falla, conservar la versión anterior solo dentro de sus límites de vigencia y mostrar esos límites. No renovar fechas de consulta, estado de actualidad ni hashes sin una lectura real. Si una pregunta necesita datos vigentes ausentes, abstenerse; no usar un documento histórico como convocatoria actual. No activar documentos nuevos sin revisión para completar cobertura.

Las estimaciones deben mantener etiqueta de no confirmación, antecedentes y método. Si cambian los antecedentes, revisar la derivación y sus casos; no convertir una estimación en publicación oficial ni ajustar ventanas para que parezcan actuales.

## Evidencia y tareas posteriores

Registrar versión, responsable de preparación/revisión, fuentes, cambios, comandos reales y resultados en un informe de evaluación. No registrar conversaciones o audio de visitantes para mantener el corpus.

M1 especifica este procedimiento y sus límites. M3 implementa ingesta e índice; M8 instalación/actualización/reversión; M9 prueba arranque sin Internet, dependencias externas y recuperación. Las credenciales, proveedores cloud y envíos externos implícitos continúan excluidos.
