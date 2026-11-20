# M1 — Fuentes públicas: primer conjunto trazable

Consulta y preparación: 2026-11-20. Estado: cuatro resúmenes de documentos y ocho entidades preparados para revisión; no corpus aceptado, índice ni aplicación. Todos los registros conservan `review_status: review_pending`. Esta entrega avanza M1-05/M1-06 sin declararlas completadas.

## Propósito y proceso

Convertir material público verificable en conocimiento pequeño y trazable para las categorías acordadas. Una fuente localizada por búsqueda es candidata; abrir su original permite leerla; guardar una captura identifica lo que se observó; resumir y revisar genera un documento del corpus. Esas etapas no son intercambiables: un resultado HTTP 200 podría contener una restricción, no la publicación solicitada.

Se priorizaron la universidad y publicaciones institucionales externas sobre ella, comprobando que se tratara de la Universidad Politécnica de Victoria en Tamaulipas. Solo se hicieron lecturas públicas sin credenciales, formularios, cursos autenticados, perfiles de estudiantes o recopilación de matrículas. No se desactivó TLS ni se intentó superar CAPTCHA. Las capturas de trabajo están en `runtime/sources/2026-11-20/`, fuera de Git; los resúmenes propios están en `evaluation/datasets/public/documents/`.

## Alternativas de lectura y evidencia

| Método | Utilidad y límite | Resultado observado |
| --- | --- | --- |
| HTTPS directo con biblioteca estándar y TLS verificado | Permite conservar bytes originales, URL final, fecha, tipo y SHA-256; hay que comprobar contenido y redirecciones | Portadas Eclass/SIC y nota de oferta capturadas. Sitio principal/SIISU y PDF de convocatoria devolvieron error de cadena de certificado. |
| Herramienta web sobre la URL original | Permite leer el artículo cuando el cliente directo no entrega la publicación; su extracción no es un HTML original | Nota de admisión abierta completa mediante herramienta web; se guarda resumen propio y metadatos, no se inventa un hash del servidor. |
| Resultado de buscador | Descubre documentos y posibles periodos, sin probar lectura o vigencia | Convocatorias de 2024/2025 quedan como candidatas; no se derivan fechas futuras de sus snippets. |

La captura directa de la nota de admisión redirigió a una página CAPTCHA de un tercero. Ese cuerpo se descartó y no respalda el documento: ni su 200 ni su hash se confundieron con la noticia. La restricción no se resolvió ni se evadió. La herramienta web ya disponía de una lectura del original; su resumen se identifica separadamente como `web_tool_summary`.

## Documentos preparados y cobertura

| Documento e ID | Fuente original | Alcance temporal y límite |
| --- | --- | --- |
| `upv-eclass-public-home` | [Portada Eclass](https://eclass.upvictoria.edu.mx/) | Propósito, navegación visible y contacto institucional publicados. No hay fecha de actualización declarada; no verifica acceso al contenido de cursos ni oferta vigente. |
| `sic-upv-location-contact` | [Ficha SIC de la UPV](https://sic.gob.mx/ficha.php?disciplina=&table=universidad&table_id=3497) | Ubicación general y contacto genérico; última modificación declarada 2025-06-09, registrada como actualización, no fecha de publicación. No es mapa interior ni prueba de ubicación del kiosco. |
| `tamaulipas-upv-programs-2025` | [Boletín UPV-026-2025](https://tamaulipas.gob.mx/2025/09/consolidara-upv-liderazgo-academico-en-ciclo-escolar-2025-2026/) | Publicación 2025-09-03 que describe programas del ciclo 2025–2026; no se presenta como oferta actual de ingreso en noviembre de 2026. |
| `tamaulipas-upv-admission-2025` | [Boletín UPV-017-2025](https://tamaulipas.gob.mx/2025/05/realiza-upv-examen-de-admision-a-aspirantes-de-nuevo-ingreso/) | Noticia publicada 2025-05-27 sobre un examen realizado. No contiene en el resumen un calendario vigente; su publicación no prueba la fecha exacta del examen. Captura de tipo `web_tool_summary`. |

Se preparó al menos un registro temático para plataforma/contacto, ubicación, oferta histórica y antecedente de admisión. Esto no satisface todavía la cobertura vigente de todas las categorías: la fuente de carreras y admisión es histórica, el directorio de profesores no se corroboró y la lectura del sitio principal/SIISU sigue pendiente por los errores observados. No se rellenan esas carencias con datos inventados.

## Estructura y procedencia

Cada documento incluye identificador, título, versión `1.0.0`, `source_type: official_public`, URL original, publicador, fecha de consulta, publicación si consta, texto propio, estado de vigencia, localización y referencia/hash de captura. `published_at: null` significa que no se pudo establecer; SIC conserva por separado `source_updated_at`. Las publicaciones históricas identifican su periodo explícitamente.

Para tres fuentes `capture_kind: http_html` indica que el hash corresponde a bytes HTML conservados localmente. Para admisión `capture_kind: web_tool_summary` indica que el hash corresponde al archivo de resumen propio y metadatos elaborado tras leer la URL con la herramienta web; **no** es hash del HTML original. Sus metadatos incluyen herramienta, localización y ausencia de captura HTML original. Esto conserva evidencia del trabajo realizado con un límite explícito de reproducción.

Los hashes permiten comprobar los archivos locales actuales. Como `runtime/` no se versiona, otro clon deberá volver a capturar fuentes o recibir la captura autorizada por un mecanismo de revisión; el hash por sí solo no descarga ni reproduce una página. El servicio no debe activar automáticamente documentos pendientes de revisión humana.

No se copiaron sitios ni artículos completos al corpus: los cuatro contenidos son resúmenes propios de menos de 150 palabras, con atribución y enlaces. Las páginas no ofrecieron una licencia abierta explícita en la evidencia seleccionada; no se presume permiso para redistribuir todos sus recursos o imágenes.

## Entidades y relaciones comprobables

`evaluation/datasets/public/entities.json` contiene el campus como ubicación general, Eclass como plataforma pública y seis programas nombrados en el boletín de 2025. Cada entidad refiere documentos y versión; los programas declaran periodo histórico y estado de admisión actual no verificado. La entidad de campus conserva el enlace de ubicación publicado por SIC, no un punto deducido para el kiosco.

No se crean profesores, edificios, cubículos, coordenadas interiores o rutas. El correo de administración Eclass y el genérico institucional del SIC se incluyen por su función publicada; se omite el correo de persona que aparece en SIC porque en esta lectura no se estableció una función/carrera suficiente para incorporarlo al directorio solicitado.

## Estimaciones y siguientes actividades

No se calculó ninguna ventana de inscripción. Una noticia de un examen de 2025 no proporciona una serie de periodos de solicitud, y las convocatorias originales no pudieron leerse con TLS verificado desde este entorno. Los rangos solo se prepararán con antecedentes suficientes, método y etiqueta de estimación no confirmada, conforme a la decisión 0004. El registro histórico no se convierte en una convocatoria vigente.

Falta revisar independencia y fidelidad de los resúmenes, confirmar vigencia/cobertura con fuentes actuales, formalizar esquema de documentos si se adopta para ingesta, preparar casos con año explícito y abstención sobre calendario actual, y realizar revisión humana M1-08. La ejecución RAG y pruebas del producto siguen en etapas posteriores.

## Verificación realizada

Se comprobó mediante un script local de lectura JSON: cuatro IDs de documento únicos, ocho IDs de entidad únicos, contenidos de máximo 150 palabras, existencia de las cuatro capturas referidas, SHA-256 de cada archivo y referencias de entidad resolubles a documento/versión. Todos mantienen `review_pending`. Esta comprobación estructura/trazabilidad no constituye validación institucional, revisión humana ni fidelidad semántica automatizada.
