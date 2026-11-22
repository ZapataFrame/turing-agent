# M1 — Recolección de PDFs públicos

Consulta: 2026-11-21. Incremento local de adquisición, previo a extracción y revisión.

## Problema y alternativas

El listado de `/wp-content/uploads/` no está disponible. No se intentan adivinar
nombres ni sortear restricciones. Se compararon dos mecanismos públicos:

- Sitemap y enlaces HTML: conserva contexto de publicación y encuentra recursos
  antiguos, pero necesita recorrer páginas y no garantiza enumerar adjuntos.
- API REST de medios WordPress: permite paginar y filtrar por MIME sin sesión.
  La UPV respondió HTTP 200; `X-WP-Total: 6392`, `X-WP-TotalPages: 64`
  para `mime_type=application/pdf&per_page=100`. Se elige para este incremento.

La entrada es el catálogo público, la salida un inventario y PDFs locales con
procedencia. Ejemplo: un mapa curricular conserva URL, título del adjunto,
consulta y hash; después otro proceso extraerá páginas, revisará vigencia y
producirá chunks. Descargar no activa conocimiento en el kiosco.

## Fuentes y comprobación

- https://developer.wordpress.org/rest-api/reference/media/ — listado de medios,
  `mime_type`, `source_url` y paginación.
- https://www.sitemaps.org/protocol.html — alternativa de descubrimiento.
- https://docs.python.org/3.14/library/urllib.robotparser.html — reglas de rastreo.
- https://www.upvictoria.edu.mx/robots.txt — permite el sitio excepto wp-admin;
  anuncia sitemap.xml y sitemap.rss.
- https://www.upvictoria.edu.mx/wp-json/wp/v2/media?mime_type=application/pdf&per_page=100&page=1&_fields=id,date,modified,title,source_url,link
  — experimento anterior; el total es una observación, no una garantía permanente.

Se reutiliza Python 3.14 de la aplicación y su biblioteca estándar, sin añadir
servicios ni dependencias. Consumo acotado por página y por archivo; RAM máxima
real y rendimiento Windows pendientes. No se modifica la licencia del proyecto
ni se deducen derechos de redistribución de los PDFs por su acceso público.

El servidor sigue omitiendo el intermedio Sectigo R36. Se comprobó el certificado
con `openssl verify` contra raíces del sistema y el intermedio local de la sesión
anterior. El descargador permite añadir ese PEM, mantiene hostname y exige una
cadena completa hasta raíz confiable, sin `PARTIAL_CHAIN` ni modo inseguro.

## Alcance y límites

La implementación usa pausa entre peticiones, reglas robots, límites de tamaño,
HTTPS y hosts explícitos, rechaza redirecciones fuera de alcance, comprueba la
firma PDF y conserva SHA-256. La selección por títulos/URLs es una preselección;
no detecta datos personales dentro de un PDF ni acredita su actualidad. No se
recopila indiscriminadamente el catálogo completo como archivos. El inventario
contiene solo metadatos públicos de adjuntos, sin usuarios ni credenciales.
Se excluyen títulos que indiquen registros personales. Cualquier caso dudoso
requiere revisión antes de extraer o incorporar información.

El catálogo no cubre necesariamente PDFs antiguos de `/upv/docs/`, archivos
externos, adjuntos retirados del registro ni enlaces creados por JavaScript.
No se afirma descarga de todos los PDFs de la universidad.


## Validación local

La paginación de las 64 páginas produjo 6,331 IDs distintos, frente a 6,392
anunciados por la API; no se atribuye una causa sin comprobarla. Se encontró el
mapa de Mecatrónica proporcionado por el usuario. Se afinó la selección para
excluir horarios de asignaturas y posibles relaciones de becas; la selección
final del filtro predeterminado contiene 219 referencias, con vigencia desconocida.

Se ejecutaron 55 pruebas unitarias (una omitida), 14 de integración, comprobación
de artefactos M1 y comparación de recuperación `--top-k 2`. Pasaron. Las suites
que abren loopback se repitieron fuera del sandbox tras errores de permisos de
sockets; no fue un defecto del producto. Cuatro pruebas del descargador cubren
alcance HTTPS, exclusión de registros personales, firma PDF, límites de cantidad,
deduplicación, reanudación y reparación de archivos locales alterados.
No hubo cambios de interfaz, voz ni avatar; no se ejecutó navegador para este incremento.
Los avisos y límites de uso están documentados en la guía de operación.
