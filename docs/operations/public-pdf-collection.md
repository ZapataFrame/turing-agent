# Descargar PDFs públicos de la UPV

El descargador consulta el catálogo público de medios de WordPress, sin listar
carpetas, iniciar sesión ni adivinar archivos. No necesita paquetes nuevos.
Ejecutar desde la raíz del repositorio con el Python del proyecto:

```bash
python scripts/collect_public_pdfs.py
```

Guarda en `runtime/pdf-collection/`:

- `catalog.json`: inventario público completo recuperado de la API.
- `pdfs/`: PDFs seleccionados, con nombre precedido por hash.
- `manifest.jsonl`: una referencia por descarga, con ID, versión SHA-256,
  título publicado, URL original/final, página de publicación, consulta UTC,
  entidad publicadora, tamaño, ruta, estado `review_pending` y derechos
  `usage_rights: not_verified`.
- `errors.jsonl`: fallos de descarga; se pueden volver a intentar.
- `last-run.json`: conteos de la última ejecución.

El título y las fechas del adjunto WordPress no sustituyen al título o las fechas
que aparecen dentro del documento. `validity: unknown` exige revisar periodo y
aplicabilidad antes de construir chunks para atención real.

## Seleccionar y retomar

Por defecto selecciona hasta 250 descargas nuevas de planes, mapas, reglamentos,
calendarios, convocatorias y otros documentos relacionados. Cada petición espera
al menos un segundo; también respeta el retraso y reglas de robots.txt. Excluye
indicadores de expedientes, nómina, matrículas, listados personales y similares.
El filtro analiza títulos/URLs, no el contenido: revisar los PDFs antes de extraer
información y descartar cualquier documento con datos personales fuera de alcance.

```bash
# Solo construir el inventario, sin descargar PDFs.
python scripts/collect_public_pdfs.py --catalog-only

# Usar el inventario ya obtenido y descargar hasta 300 archivos nuevos.
python scripts/collect_public_pdfs.py --reuse-catalog --max-pdfs 300

# Elegir otro subconjunto por título o URL, sin acentos.
python scripts/collect_public_pdfs.py --reuse-catalog --include 'mapa|curricul|reglamento'
```

Para una selección explícita, `--ids 45347,42883,40798,39771` limita la descarga
a esos IDs del inventario. Mantiene el filtro `--include` y las exclusiones personales;
rechaza IDs ausentes en lugar de descargar una selección parcial. El [piloto de
PDFs](../../evaluation/datasets/pdf-pilot/README.md) registra un conjunto pequeño
con preguntas y evidencia antes de comparar embeddings.

Al repetir, comprueba el hash de los archivos locales y omite los ya descargados;
los faltantes o alterados se vuelven a descargar. Si dos URLs devuelven el mismo
contenido, conserva ambas procedencias y una sola copia física. No ejecutar dos
instancias sobre la misma carpeta. El catálogo parcial se conserva si se interrumpe
su construcción, pero ese inventario se vuelve a consultar desde la primera página.

La reanudación no comprueba cambios remotos de un PDF ya descargado. Para una
captura actualizada independiente, indicar otra carpeta con `--output`, por ejemplo
`runtime/pdf-collection-2026-12-01`. `--reuse-catalog` conserva la fecha de
descubrimiento anterior. Usar el catálogo recién consultado para ver nuevos adjuntos.

## Cadena TLS incompleta del servidor

El 2026-11-21 la UPV omitía el intermedio Sectigo R36. En este checkout existe
un PEM obtenido durante la investigación anterior. Se comprobó su cadena hasta
raíces del sistema; no se debe sustituir por un certificado arbitrario.

```bash
python scripts/collect_public_pdfs.py \
  --ca-file runtime/sources/2026-11-20/refresh/sectigo-dv-r36-intermediate.pem
```

Añadir el mismo `--ca-file` a los ejemplos de selección/reanudación si el servidor
sigue incompleto. El archivo local no forma parte del repositorio. En otro equipo
hay que obtener y comprobar el intermedio indicado por la cadena actual, o esperar
la corrección del servidor. No desactivar TLS. Si vuelve a fallar, revisar el error:
certificados, red y condiciones de acceso pueden cambiar.

## Límites

El inventario no garantiza encontrar PDFs externos, no registrados en WordPress
o históricos de `/upv/docs/`. Los errores y límites impiden afirmar una descarga
completa. No se modifica el corpus activo ni su registro de revisiones. El chunking,
OCR si hay escaneos, revisión de datos personales, vigencia y aceptación son pasos
posteriores. Acceso público no implica licencia libre para redistribuir los archivos.


## Derechos de uso: comprobación del 2026-11-21

Se leyó https://www.upvictoria.edu.mx/privacidad/ por HTTPS verificado. Es un
aviso del tratamiento de datos por la universidad, no una licencia del corpus.
El pie indica derechos reservados y el enlace «Términos y condiciones» apunta
a `#`; esta inspección no encontró una autorización general de reutilización.
La ausencia de condiciones localizadas no demuestra que no existan otras.

Se consultó la [Ley Federal del Derecho de Autor](https://www.diputados.gob.mx/LeyesBiblio/pdf/LFDA.pdf),
texto de Cámara de Diputados con reforma indicada al 14-05-2026. Los artículos
27 y 148 distinguen derechos de explotación y excepciones sujetas a condiciones.
No se concluye que todo documento público sea de dominio público ni que un MVP
académico quede automáticamente autorizado. Las reglas de robots regulan el
rastreo; no otorgan derechos de autor.

La colección permanece local, sin publicar archivos, generar chunks ni enviar
contenido a proveedores externos. Para desplegar el kiosco públicamente conviene
obtener autorización escrita de la UPV sobre documentos y usos previstos; revisar
por separado materiales de terceros, datos personales y condiciones aplicables.
Esta comprobación orienta el trabajo técnico y no constituye un dictamen jurídico.
