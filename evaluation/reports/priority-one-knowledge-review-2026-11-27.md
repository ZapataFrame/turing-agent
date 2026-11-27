# Prioridad 1: inscripción, trámites y credencial

Revisión iniciada el 27 de noviembre de 2026. Documento de trabajo; no cargar al RAG.

## Evidencia revisada

Se leyeron las fuentes LaTeX `02-enrollment-and-reenrollment.tex`, `08-academic-procedures.tex` y `09-student-id-card.tex`, el registro de faltantes, el inventario local de páginas públicas y la captura `runtime/rag-prep/html-pages/constancia.txt`.

La captura identifica la URL pública https://www.upvictoria.edu.mx/constancia/ y la modificación `2022-02-18T19:20:58`. Publica un procedimiento aplicable a constancia, kárdex e historial: solicitar referencia a Recursos Financieros, pagar en sucursal, enviar el comprobante a Servicios Escolares y recoger el impreso tras la notificación. El paso de las 24 horas nombra expresamente la constancia escaneada; su aplicación a otros documentos requiere confirmación. También publica correos, extensiones y horarios ya incorporados a los documentos 02 y 08. Su antigüedad obliga a separar contenido localizado de vigencia confirmada.

La búsqueda pública no localizó evidencia nueva pertinente para completar estos huecos. La apertura directa de constancia, aspirantes, reinscripción y tarifas falló por inaccesibilidad o tiempo de espera. No se considera probado que no existan otras publicaciones. No se accedió a plataformas privadas ni se contactó a terceros.

## Datos que se deben completar

| Tema | Pregunta concreta | Estado |
| --- | --- | --- |
| Inscripción | ¿Qué documentos se entregan, originales/copias, formato digital y fechas? ¿Difieren por nivel o generación? | Pendiente de evidencia pública |
| Atención | ¿En qué edificio, planta y ventanilla están Servicios Escolares y Recursos Financieros? ¿Siguen vigentes los horarios publicados? | Ubicación pendiente; horarios localizados, vigencia pendiente |
| Incidencias | ¿A quién se reportan la boleta no recibida, el pago sin reflejar y los errores de carga? ¿Qué comprobantes se requieren y en qué plazo? | Pendiente de evidencia pública |
| Credencial | ¿Qué se pide para primera expedición, renovación y reposición? ¿Foto digital o tomada en campus? | Pendiente de evidencia pública |
| Entrega de credencial | ¿Dónde se solicita/recoge, cuánto tarda, qué vigencia tiene y cómo se corrigen datos? | Pendiente de evidencia pública |
| Otros trámites | ¿Cómo se solicitan certificado, baja, cambio de carrera, equivalencias y revalidaciones? ¿Qué formatos y tiempos tienen? | Tarifas localizadas; pasos y tiempos incompletos |
| Entrega de documentos | ¿Las 24 horas se aplican también al kárdex y al historial? ¿Son hábiles y desde qué momento se cuentan? | La captura solo especifica constancia, sin aclarar esos extremos |
| Próximo periodo | ¿Existe aviso operativo público para enero–abril de 2027? | No localizado en la revisión actual |

## Próximo paso

Recibir las aportaciones del usuario indicando carrera, periodo y origen de cada dato. Registrar por separado lo proporcionado por el usuario y lo respaldado por una publicación pública. Incorporar a los PDF únicamente los datos con procedencia pública verificable, conservar sus condiciones de aplicación y actualizar versiones, control interno, fuentes y compilación.

No se modificaron los PDF en esta revisión inicial. La aclaración del plazo de entrega del documento 08 se registra para el siguiente incremento de contenido; no se da por corregida aquí.

## Incorporación posterior autorizada por el usuario

Tras las aclaraciones y la instrucción expresa de incorporarlas, se editaron los documentos 01, 02, 05, 06, 07, 08, 09 y 13. El control interno conserva las aportaciones del chat y su confirmación pública pendiente; esta incorporación editorial no acredita una revisión institucional. El apartado anterior «No se modificaron los PDF» describe únicamente la revisión inicial.

Verificación: compilación con `bash .agents/skills/upv-official-rag-docs/scripts/build_and_verify.sh` pasando las ocho rutas listadas en `runtime/rag-prep/user-additions-files.txt`; ocho resultados `OK`, sin advertencias de la auditoría. Se renderizaron e inspeccionaron las ocho primeras páginas a 150 dpi, incluida la tabla de directorio, y una página interior de inscripción con la nueva lista documental. Se cotejaron las ocho versiones con `document-control.json`, se comprobó texto extraíble y se actualizó el ZIP de 38 PDF. Registro de compilación: `runtime/rag-prep/user-additions-build.txt`. `git diff --check` pasó.

Se mantienen pendientes el contraste público, la resolución de diferencias sobre BIS y horarios, y las pruebas de ingesta/recuperación con Docling. No se activó ni reindexó el catálogo operativo.
