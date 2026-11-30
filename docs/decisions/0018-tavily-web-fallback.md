# 0018 — Tavily como respaldo del conocimiento local

Fecha: 2026-11-30. Estado: elegido por el usuario e implementado localmente; Search y Extract ensayados con cuenta real, aceptación pendiente.

## Contexto

El usuario solicita buscar información pública cuando falte evidencia local, mostrar fuentes y utilizar Tavily. Sustituye la propuesta de Brave de la [investigación](../research/web-search-fallback.md). El alcance parte de [WEB-FALLBACK-01](../specifications/web-search-fallback.md).

## Decisión

- Ollama sigue como lector y compositor local. Solo ramas explícitas de ausencia de cobertura habilitan la herramienta: ningún pasaje, falta del tipo de dato solicitado o campo académico ausente. Fallos de motor/índice, saludos, privacidad, aclaraciones y conflictos detectados no son disparadores.
- Para noticias o sucesos con «hoy», «ayer» o «anteayer», resolver el día en `America/Monterrey` y comprobar fecha completa y lugar en el contenido recuperado antes de enviarlo al selector. Una coincidencia genérica con «día», «ciudad» o «Victoria» no demuestra cobertura. La ausencia comprobada activa Tavily con `topic: news`, fecha explícita y ventana de publicación; el contenido extraído debe conservar fecha y lugar. Si falta la base IANA en Windows, el calendario del prototipo usa UTC-6. No se garantiza cobertura exhaustiva de noticias ni se confunde fecha de publicación con fecha del suceso.
- Usar endpoints TLS fijos de **Tavily Search y Extract** con `aiohttp`, ya fijado en el lockfile. Sin SDK ni LLM externo. Search usa profundidad `basic`, seis candidatos y sin respuesta generada; Extract lee hasta dos páginas por subpregunta. Los snippets no son evidencia.
- Para consultas UPV, añadir Universidad Politécnica de Victoria y filtrar a `upvictoria.edu.mx`, `tamaulipas.gob.mx` y `gob.mx`. El periodo explícito debe aparecer en el contenido. Un dominio admitido no acredita por sí solo cada dato.
- Admitir HTTPS público sin credenciales ni puertos ajenos a 80/443, comprobar DNS público y aceptar solo URLs extraídas que coincidan con las seleccionadas. El kiosco nunca descarga esos destinos: extracción y redirecciones pertenecen a Tavily. No afirmar control sobre cada conexión interna del proveedor ni paginación PDF verificada.
- Enviar solo la subpregunta pública y contexto institucional. Bloquear identificadores, correos, teléfonos, credenciales o marcadores personales antes de la llamada. Es un filtro conservador, no una garantía general de anonimización; ante el bloqueo, pedir reformular.
- Guardar `TAVILY_API_KEY` fuera de `Config`, JSON del supervisor, interfaz y respuestas. Activación mediante `UPV_WEB_SEARCH_ENABLED=true`. Sin clave o cuota, conservar consultas locales y expresar indisponibilidad.
- Emitir citas `public_web`, origen `web`, título/dominio, URL, hash y consulta. No atribuir carácter oficial ni publicador conocido sin respaldo. Solo metadatos de cita en memoria de sesión; sin páginas ni consultas en el catálogo. Cancelación, nueva consulta y cierre invalidan referencias.
- Search: 8 s; Extract: 6 s; recorrido externo: 17 s; selección web: hasta 15 s. Plazo interno compartido de hasta 55 s, sin nueva búsqueda si quedan menos de 10 s ni reintentos ante 429. Son límites, no latencias medidas.
- Habilitar Tavily conserva el presupuesto de interpretación local de hasta 35 s; dos preguntas lo comparten. Los fallos de esa interpretación conservan su tratamiento independiente y no disparan búsqueda web.

## Consecuencias y límites

El modo conectado envía consultas a Tavily y depende de disponibilidad, créditos y condiciones. No es completamente offline; inferencia y preguntas con cobertura local permanecen locales. Esta autorización no contrata servicios ni amplía el corpus.

Respuestas de API limitadas a 1 MiB; contenido extraído a 100 000 caracteres; evidencia seleccionada a 1 800 por fuente. Se descartan párrafos demasiado largos, páginas ilegibles y periodos distintos. Sin OCR web, rastreo, reformulación automática ni páginas PDF comprobadas; se enlaza la URL pública leída.

La interfaz anuncia el posible uso de internet antes del envío, conserva Detener y distingue fuentes locales/web y consulta. El MVP usa un estado conjunto; fases detalladas y extractos expandibles siguen pendientes. Las pruebas simuladas no acreditan resultados reales, retención del proveedor, Windows ni aceptación humana.

## Fuentes

- [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search).
- [Tavily Extract](https://docs.tavily.com/documentation/api-reference/endpoint/extract).
- [Operación](../operations/tavily-web-search.md) e [informe técnico](../../evaluation/reports/tavily-web-fallback-2026-11-30.md).

Actualización: la [decisión 0019](0019-unlimited-query-processing.md), solicitada por el usuario el 2026-11-30, retira los tiempos máximos de procesamiento descritos aquí. Los resultados medidos se conservan como evidencia histórica.
