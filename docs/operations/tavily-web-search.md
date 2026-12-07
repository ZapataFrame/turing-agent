# Búsqueda web con Tavily

Por defecto las consultas se resuelven con el catálogo PDF local. Solo una pregunta admitida de orientación UPV y sin cobertura del dato solicitado puede activar Tavily, si está habilitado. Search encuentra fuentes públicas y Extract lee hasta dos páginas por subpregunta. Ollama selecciona y verifica pasajes de esas páginas. La interfaz distingue **Fuente web** y muestra dominio, enlace y fecha de consulta. [Decisión 0018](../decisions/0018-tavily-web-fallback.md) · [Controles del asistente](../decisions/0026-grounded-assistant-and-safety.md)

Define la activación y la clave en `.env`.

```dotenv
UPV_WEB_SEARCH_ENABLED=true
TAVILY_API_KEY=tu_clave_privada
```

Con `--config RUTA`, activa `"web_search_enabled": true` en el JSON y mantén la clave en `.env` o el entorno. Reinicia el kiosco. `/api/health` distingue activación y presencia de clave. Search y Extract requieren internet y pueden consumir créditos. [Panel de Tavily](https://app.tavily.com/)

Solo se envía la subpregunta pública con su contexto institucional. El filtro rechaza marcadores de datos personales y credenciales. Saludos, respuestas locales y errores del índice o del modelo quedan fuera del recorrido web. Las consultas y páginas leídas quedan fuera del catálogo y la sesión invalida sus referencias al reiniciarse. Para noticias, el kiosco resuelve «hoy», «ayer» y «anteayer» según el calendario de Monterrey y exige evidencia del lugar y día pedidos.

Para verificar con una cuenta propia, prueba una consulta cubierta por un PDF y luego una pregunta UPV concreta cuyo dato falte en los documentos. Para un docente identificado en el catálogo se pueden consultar perfiles académicos verificables; una ficha con el grado, pero sin la institución que lo otorgó, no responde dónde lo cursó. Abre las citas y coteja las páginas. Las consultas generales, los mensajes de riesgo y los errores de índice o modelo no disparan búsquedas. Si el proveedor no aporta un pasaje suficiente o no se acredita la vigencia solicitada, el kiosco lo indica. Las pruebas automatizadas simulan el proveedor y no consumen créditos. [Pruebas](../../CONTRIBUTING.md#verificacion)
