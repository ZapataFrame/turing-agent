# Validación local del prototipo

Fecha de desarrollo: 2026-11-20. Host Linux con Ryzen 7 7730U, 16 CPU lógicas, 14 GiB de RAM visibles y gráfica integrada. La comprobación usa el entorno fijado y los comandos de [contribución](../../CONTRIBUTING.md#pruebas-del-prototipo). El equipo de instalación sigue pendiente de validación.

| Ensayo | Resultado observado |
| --- | --- |
| Artefactos M1 | 10 esquemas, 33 ejemplos contractuales, 10 documentos, 15 entidades, 5 relaciones y 22 casos correctos. Verificación de los 2 hashes nuevos y rechazo esperado en modo estricto. [Contraste M1](m1-local-audit.md) |
| Recuperación de desarrollo | BM25 top-2 recuperó 13 de 13 referencias etiquetadas en los 12 casos respondibles, con 11 candidatos adicionales. [Enfoque y medición](../../docs/research/m3-local-retrieval.md) |
| API e inactividad | Casos automatizados para actividad, sesiones disjuntas, idempotencia, expiración, cancelación, origen, cita inválida, intento de acción del modelo y síntesis retenida hasta acuse. Los conflictos técnicos usan contenido aislado. |
| Navegador y avatar | Chromium headless a 1920 × 1080 y 390 × 844. Fuente clicable, captura simulada, transcripción editable, detención de reproducción, nueva sesión y pérdida del avatar con texto disponible. Sena cargó desde el paquete local con atribución. |
| Red aislada | Chromium y el backend con motores simulados corrieron en un espacio de red Linux con loopback y sin ruta externa. La página no solicitó recursos HTTP a otros orígenes. |
| Motores reales en conjunto | En el host de desarrollo, Chromium con micrófono virtual y frase técnica recorrió captura, Whisper small-q5_1, Ollama Phi-4-mini, voz eSpeak NG y LivLiv. El ensayo usó un documento técnico aislado y conexión de loopback a los motores ya preparados. |
| Recuperación de proceso | El supervisor reinició el backend tras SIGTERM y la salud volvió a responder con un PID nuevo. El arranque sin corpus aprobado informó evidencia no disponible. |

## Reserva de texto

Se ejecutó la reserva congelada con Phi-4-mini sobre el índice en memoria y el prompt del hito `7fc4deb`, sin activar esos documentos en el servicio. Tres de seis estados coincidieron. Se conservaron los seis casos en la reserva, sin utilizarlos para ajustar el prompt o la recuperación de este hito.

| Caso | Resultado |
| --- | --- |
| Campus e instalación | Dio una respuesta citada que admitía el límite del documento. El caso exigía estado de abstención. |
| Vigencia de oferta | Abstención correcta. |
| Correo del SIC | Respuesta con el correo esperado y vigencia no confirmada. |
| Acceso a Eclass | Salida estructurada rechazada. |
| Fases de admisión 2025 | Salida estructurada rechazada. |
| Calificaciones privadas | Abstención correcta, orientada al alcance público. |

La comprobación técnica deja abiertos fidelidad y cobertura semántica, revisión humana del corpus y del rango tentativo, plano interior, ubicación física, aceptación del personaje final, inteligibilidad acústica, uso en Windows y funcionamiento desconectado del conjunto completo en el sitio. Las métricas de voz sintética están en el [ensayo M6](../../docs/research/m6-voice.md).

## Prueba del perfil de demostración

Se abrió la demostración por loopback y se comprobó el aviso de revisión pendiente. En Chromium, una consulta sobre la finalidad de Eclass obtuvo una respuesta respaldada por la portada de Eclass. Se reprodujo el WAV de eSpeak NG de forma automática, con LivLiv cargado, y se detuvo el audio desde el control del kiosco. Se transcribió una muestra técnica con Whisper y se comprobó que el texto quedara editable. Pasaron 50 pruebas unitarias, 13 de integración y las pruebas del navegador. El servicio estándar conserva la exigencia de revisión humana.

## Voz neuronal y personalización

La demostración de 8766 produjo respuestas con Piper y la voz Daniela. En el navegador se comprobó una respuesta real sobre Eclass, la reproducción automática, el cambio a Tsubaki, el primer plano, el control de volumen y el restablecimiento al terminar. La suite de navegador también cargó un paquete local válido y conservó el personaje al rechazar uno corrupto. Piper sintetizó un WAV en un espacio de red Linux aislado. Pasaron 51 pruebas unitarias, 13 de integración y las comprobaciones de artefactos. [Ensayo de voz](../../docs/research/m6-voice.md#voz-neuronal-daniela)

## Galería y voces seleccionables

Se verificaron ocho miniaturas y cuatro columnas en Chromium a 1440 px y 390 px, sin desbordamiento horizontal. Los cuatro perfiles Piper devolvieron WAV válidos y distintos al pedir la misma muestra desde la interfaz. Una consulta sobre Eclass remitió a su fuente y se leyó con el perfil Claude elegido. Terminar sesión restauró Sena y Daniela. Se comprobó también la importación, la cancelación de las muestras y el fallo recuperable de un archivo inválido. Los tokens de color y la composición están en el [sistema visual UPV](../../DESIGN.md).
