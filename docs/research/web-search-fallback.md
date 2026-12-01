# Búsqueda web de respaldo: evaluación para el kiosco

Fecha de consulta: 2026-11-30. Estado: investigación documental; Tavily elegido después por el usuario e implementado con pruebas simuladas. Credenciales, contratación y mediciones reales pendientes. Apoya la [especificación](../specifications/web-search-fallback.md).

## Necesidad y arquitectura existente

El usuario solicita buscar en internet únicamente cuando falte información local, mostrando las fuentes. El kiosco actual distingue conversación social y consultas factuales, consulta PDF activos y utiliza Ollama local. Su estado público `no_evidence` también aparece cuando no termina la interpretación: no basta como disparador de una búsqueda externa. Se necesita una causa interna diferenciada y cobertura por parte de la pregunta.

El acuerdo offline anterior sigue sirviendo para las consultas locales. El respaldo web introduce una capacidad opcional conectada expresamente solicitada; no convierte la inferencia en cloud ni actualiza automáticamente el corpus. Las herramientas web de esta sesión de Codex sirven para investigar, pero no constituyen una dependencia disponible dentro de la aplicación.

## Alternativas documentadas

| Alternativa | Capacidad y requisitos | Costo y mantenimiento | Español, Windows y operación local |
| --- | --- | --- | --- |
| Brave Web Search API | Búsqueda mediante API y token de suscripción; resultados con enlaces. El backend debe comprobar el contenido utilizado. | Servicio externo con cuotas y límites; precio y plan por confirmar antes de activar. No necesita alojar otro buscador. | Documenta opciones de idioma y país. Cliente HTTP compatible con el backend; prueba en Windows pendiente. Ollama continúa local. |
| SearXNG propio | Metabuscador con API HTTP; JSON requiere configuración explícita. No depender de instancias públicas ajenas. | Otro servicio que instalar, fijar y mantener; sus motores externos pueden rechazar consultas. Costos de infraestructura y consumo sin medir. | Su API permite idioma. Despliegue y rendimiento en Linux/Windows pendientes; alojarlo localmente no elimina las solicitudes a motores externos. |
| Tavily Search | API con token, filtros de dominio y opciones de contenido. Puede devolver extractos o contenido más amplio. | Servicio externo con créditos; precio, retención y condiciones por confirmar. Se desactivaría su respuesta generada para mantener Ollama como lector. | Compatible mediante HTTP; disponibilidad de resultados españoles y validación Windows pendientes. |

Fuentes primarias:

- [Brave Web Search API](https://api-dashboard.search.brave.com/api-reference/web/search/post): autenticación, consultas, idioma y resultados.
- [Límites de Brave](https://api-dashboard.search.brave.com/documentation/guides/rate-limiting): respuesta 429 y encabezados de cuota. No se fija aquí un plan ni una tarifa.
- [SearXNG Search API](https://docs.searxng.org/dev/search_api.html): formatos y envío de la consulta a servicios de búsqueda externos; muchas instancias públicas deshabilitan JSON.
- [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search): búsqueda, contenido y filtros. No se ensayó ninguna API contratada.

La compatibilidad indicada corresponde a integración HTTP propuesta, no a una instalación medida. Ninguna alternativa requiere RAM/VRAM de un segundo LLM en el kiosco; memoria del cliente, extracción y servicio SearXNG no fueron medidas. Los términos de las API y los derechos de cada página son independientes de las licencias del backend y del modelo.

## Propuesta inicial y selección posterior

Para el primer incremento, proponer **Brave Web Search API**, exclusivamente para localizar páginas, detrás de un adaptador sustituible. Evita añadir un servicio de buscador al equipo y conserva la extracción, selección y respuesta bajo control del backend y de Ollama. Requiere que el operador elija un plan, configure el token y habilite expresamente el modo conectado. No se asume cuenta disponible ni gasto autorizado.

SearXNG propio queda como alternativa si se decide asumir otro servicio y sus requisitos operativos. No se propone scraping de buscadores, rotación de instancias, evasión de CAPTCHA ni dependencia de páginas de resultados HTML.

**Selección posterior confirmada:** el usuario pidió implementar Tavily. Se integran [Search](https://docs.tavily.com/documentation/api-reference/endpoint/search) y [Extract](https://docs.tavily.com/documentation/api-reference/endpoint/extract) mediante el `aiohttp` existente, sin añadir SDK. Search `basic` devuelve URLs; Extract `basic`, formato `text`, obtiene el contenido, y Ollama lo interpreta localmente. Se desactiva `include_answer` para no delegar la generación factual al proveedor. La lectura gestionada reduce los destinos HTTP que maneja el kiosco; los límites y redirecciones internos de Tavily no equivalen a un lector controlado localmente. La [decisión 0018](../decisions/0018-tavily-web-fallback.md) documenta esta elección y los límites.

## Herramienta para el modelo

La [documentación de herramientas de Ollama](https://docs.ollama.com/capabilities/tool-calling) describe llamadas de herramienta y devolución de sus resultados al modelo. Eso no demuestra que el modelo y adaptador actuales soporten ese flujo. Para el MVP se propone orquestación controlada por el backend: primero acredita el fallo de cobertura local, ejecuta la búsqueda admitida y entrega pasajes y fuentes a Ollama. El modelo no decide saltarse esa condición ni obtiene acceso HTTP arbitrario. Adoptar llamadas nativas después exigiría prueba de compatibilidad, sin sustituir silenciosamente Phi-4 Mini.

## Riesgos que condicionan el diseño

- Un resultado o snippet del buscador no equivale a una página leída ni a evidencia vigente.
- Deben mantenerse institución, periodo y contexto de las condiciones; «UPV» no puede confundir Victoria con otras universidades.
- La consulta enviada debe limitarse al tema público necesario; no incluir historial, identificadores personales ni texto privado de documentos.
- La descarga de URLs públicas requiere protección frente a destinos internos, redirecciones y cambios DNS. Referencia primaria: [OWASP, prevención de SSRF](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html).
- Fallo de modelo, error del índice o conflicto documental no acreditan ausencia local y no autorizan activar la búsqueda.
- Se necesitan presupuestos compartidos de tiempo y solicitudes; no sumar un ciclo web ilimitado a los límites actuales de generación.

Las pruebas simuladas comprueban integración y fallos, no calidad de búsqueda ni rendimiento del proveedor. Las credenciales, revisión operativa de condiciones y prueba real permanecen pendientes de activación.

## Noticias con fecha relativa (2026-11-30)

La reproducción aportada por el usuario mostró que una coincidencia léxica genérica con Ciudad Victoria podía llevar un PDF irrelevante al selector local e impedir la búsqueda. Se comprueban fecha completa y lugar antes de interpretar noticias fechadas. El calendario es `America/Monterrey`; la consulta externa contiene la fecha explícita. Search usa `topic: news`, `start_date` y `end_date`, documentados por [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search). La ventana de publicación reduce candidatos, pero solo el contenido leído respalda la respuesta. Las pruebas conservan prioridad para noticias locales pertinentes y no convierten fallos técnicos en falta de cobertura.
