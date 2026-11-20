# M1 — Recuperación verificada de fuentes UPV y ampliación del corpus

Fecha: 2026-11-20. Estado: fuentes originales leídas y ocho documentos preparados; todos continúan `review_pending`. Complementa la inspección inicial, sin modificarla retroactivamente.

## Hallazgo técnico y comprobación

El sitio UPV y SIISU presentaban una cadena TLS incompleta para este cliente: faltaba el intermedio Sectigo Public Server Authentication CA DV R36. Se obtuvo el certificado indicado por el AIA y se trató como intermedio no confiable, verificándolo hasta una raíz existente del sistema. El archivo del emisor se obtuvo por HTTP tras fallar su descarga HTTPS; su confianza se estableció criptográficamente con la raíz del sistema, no por ese transporte. El contenido universitario sí se leyó por HTTPS verificado.

Comprobación ejecutada, con los archivos de trabajo guardados fuera de Git:

```bash
openssl verify -purpose sslserver -verify_hostname www.upvictoria.edu.mx -CAfile /etc/ssl/cert.pem -untrusted runtime/sources/2026-11-20/refresh/sectigo-dv-r36-intermediate.pem runtime/sources/2026-11-20/refresh/upv-leaf.pem
```

Resultado: certificado del sitio `OK`. La lectura usó `ssl.create_default_context()`, `CERT_REQUIRED`, `check_hostname=True` y `VERIFY_X509_PARTIAL_CHAIN` desactivado. No se modificó la confianza global del equipo ni se usaron `verify=False`, modo inseguro o excepciones de hostname. La selección de una raíz por el sistema y completar intermedios no equivale a desactivar verificación. Certificados y fechas pueden cambiar; este procedimiento documenta lo comprobado, no una reparación permanente del servidor.

Las cuatro páginas se leyeron nuevamente con HTTP 200 el 2026-11-20 y capturas/hash en `runtime/sources/2026-11-20/refresh/`. Se verificaron URL final, contenido y ausencia de autenticación. El helper de captura de trabajo está en runtime; todavía no constituye un servicio de ingesta reproducible del producto.

## Fuentes y conocimientos incorporados para revisión

| Fuente original | Documento | Límite |
| --- | --- | --- |
| [Oferta educativa](https://www.upvictoria.edu.mx/oferta-educativa/) | `upv-public-programs` | Listado publicado de programas; no declara actualización ni demuestra admisión abierta. |
| [Aspirantes](https://www.upvictoria.edu.mx/aspirantes/) | `upv-admission-process-2026` | Proceso de ingreso 2026 con registro e inscripción ya concluidos en la fecha de consulta. Se guarda como histórico, sin atribuir sus fechas a 2027. |
| [Comercio Internacional y Aduanas](https://www.upvictoria.edu.mx/lcia/) | `upv-lcia-public-staff` | Dos nombres, cargo, carrera y correos institucionales publicados; no se deducen cubículos/horarios o fecha de actualización. |
| [Portada SIISU](https://siisu.upvictoria.edu.mx/) | `upv-siisu-public-access` | Controles y ayuda visibles sin sesión. La interfaz de PIN no demuestra envío de un código ni autoriza entrar a cuentas. |

Son resúmenes propios de menos de 150 palabras, con atribución y referencias. La fecha de consulta no se usa como fecha de publicación o de actualización. No se recopilan matrículas, expedientes o calificaciones; el directorio se limita a los datos institucionales pertinentes autorizados por el usuario.

La lectura de la convocatoria 2026 aporta un antecedente más sólido que la noticia histórica de un examen, pero aún no proporciona una serie comparable suficiente para justificar una ventana futura. No se fabricó una estimación ni se declaró un proceso actualmente abierto. Tampoco se obtuvo un plano interno o la ubicación exacta del kiosco.

## Integración y límites

Se añadió catálogo de fuentes y registro vacío de decisiones humanas, junto con entidades y casos de desarrollo de las nuevas páginas. La reserva anterior no se modificó para ajustar respuestas. Se corrigió un criterio de desarrollo que podía aceptar la pregunta por programas sin exigir sus nombres, hallazgo de la auditoría técnica independiente.

Las pruebas comprueban estructura, relaciones, hashes y consistencia del registro de revisión. No prueban recuperación, generación, vigencia total o aceptación institucional. M1 sigue abierto hasta revisión humana y resolución de la cobertura pendiente; M2 investigará el entorno y los modelos posteriormente.
