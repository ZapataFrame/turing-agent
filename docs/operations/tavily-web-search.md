# Búsqueda web con Tavily

El perfil PDF consulta primero su catálogo activo. Si falta evidencia, Tavily Search localiza fuentes y Extract lee hasta dos páginas por subpregunta. Ollama selecciona pasajes; **Ver fuentes** muestra enlaces con **Fuente web** y fecha de consulta. Saludos, datos privados, fallos de interpretación y respuestas locales no disparan búsquedas.

## Configuración

Obtén tu clave desde el [panel de Tavily](https://app.tavily.com/) y revisa el plan y sus créditos. Search y Extract consumen créditos; una respuesta no equivale necesariamente a un crédito. El kiosco no configura contratación ni gasto.

Añade o modifica en el `.env` existente, conservando los demás ajustes:

```dotenv
UPV_WEB_SEARCH_ENABLED=true
TAVILY_API_KEY=tu_clave_privada
```

No pegues la clave en chats ni la incluyas en JSON, capturas o Git. En Linux protege `.env` con `chmod 600 .env`. Reinicia con `./start-kiosk.sh`. Las variables exportadas prevalecen sobre `.env`.

Con `--config RUTA`, añade `"web_search_enabled": true` al JSON y conserva la clave en `.env`/entorno. Para desactivar, cambia la opción a `false` en el origen de configuración correspondiente y reinicia.

`/api/health` informa `web_search_enabled` y `web_search_configured`. Configurado significa habilitado con clave presente, no autenticación o cuota verificadas. Nunca expone la clave. La integración corresponde al perfil `pdf_rag_root`; el índice JSON histórico de M1 conserva su comportamiento local.

## Pruebas sin créditos

```bash
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.unit.test_web_search tests.unit.test_kiosk_settings
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.integration.test_web_fallback
```

Simulan Tavily y comprueban privacidad, páginas leídas, citas, cuotas, prioridad local, preguntas mixtas y cancelación. Las pruebas HTTP necesitan puertos locales; no usan una clave real.

## Ensayo con tu cuenta

Tras reiniciar, prueba «Hola» y un dato presente en tus PDF: no deben llamar a Tavily. Después pregunta por un tema público concreto ausente del catálogo. **Ver fuentes** debe mostrar origen web, dominio, URL pública y consulta. Sin contenido leído o respaldo suficiente debe abstenerse. Comprueba los créditos en el panel de Tavily; el estado de salud no sustituye esa verificación.

Detener y Nueva consulta cancelan el trabajo pendiente. Las referencias se invalidan al cambiar o cerrar sesión y no se importan al catálogo. Este modo envía la consulta pública al proveedor y requiere internet. No envía audios, historiales completos ni documentos locales.

Para probar actualidad, escribe «¿Qué pasó el día de ayer en Ciudad Victoria?». El kiosco resuelve el día con el calendario de Monterrey. Comprueba primero si los pasajes locales contienen la fecha completa y el lugar; una guía que solo menciona Ciudad Victoria no impide la búsqueda web. Tavily busca noticias para el día indicado y lee las páginas seleccionadas. Si estas no respaldan fecha y lugar, informa falta de fuentes verificables. El procesamiento no tiene plazo local por defecto; puede cancelarse manualmente. Este comportamiento no convierte errores de Ollama o del índice en disparadores de búsqueda.

## Fallos previstos

- **No está disponible ahora:** clave ausente/inválida, conexión, cuota o respuesta no válida. Sin cuerpos de error del proveedor ni reintentos automáticos.
- **No encontré una fuente pública:** ninguna página admitida respalda el dato y periodo; no reutiliza snippets ni fechas de otro año.
- **Reformula la consulta:** el filtro conservador detectó datos personales, credenciales o texto demasiado extenso. Escribe solo el tema público.
- **Encontré fuentes, pero no pude completar una respuesta verificada:** no terminó la lectura dentro del plazo; no acredita ausencia de documentos.

La lectura se delega a Tavily. El kiosco no ejecuta scripts ni descarga URLs arbitrarias. Se limita a HTTPS, DNS público, URLs seleccionadas y respuestas de API de hasta 1 MiB. No acredita páginas PDF concretas ni garantiza vigencia. La [decisión 0018](../decisions/0018-tavily-web-fallback.md) registra los límites.

## Consultas sin plazo de procesamiento

Por instrucción del usuario, el kiosco usa `UPV_KIOSK_REQUEST_TIMEOUT_SECONDS=0`: Ollama, selección, composición y Tavily esperan hasta terminar, recibir un error o ser cancelados. Los tiempos de los ensayos anteriores son históricos. La decisión [0019](../decisions/0019-unlimited-query-processing.md) sustituye esos límites. Detener, Nueva consulta y Terminar sesión siguen disponibles. La inactividad vuelve a contar al finalizar el procesamiento.
