# Búsqueda web con Tavily

Por defecto las consultas se resuelven con el catálogo PDF local. Cuando falta cobertura y Tavily está habilitado, Search encuentra fuentes públicas y Extract lee hasta dos páginas por subpregunta. Ollama selecciona pasajes de esas páginas. La interfaz distingue **Fuente web** y muestra dominio, enlace y fecha de consulta. [Decisión 0018](../decisions/0018-tavily-web-fallback.md)

Define la activación y la clave en `.env`.

```dotenv
UPV_WEB_SEARCH_ENABLED=true
TAVILY_API_KEY=tu_clave_privada
```

Con `--config RUTA`, activa `"web_search_enabled": true` en el JSON y mantén la clave en `.env` o el entorno. Reinicia el kiosco. `/api/health` distingue activación y presencia de clave. Search y Extract requieren internet y pueden consumir créditos. [Panel de Tavily](https://app.tavily.com/)

Solo se envía la subpregunta pública con su contexto institucional. El filtro rechaza marcadores de datos personales y credenciales. Saludos, respuestas locales y errores del índice o del modelo quedan fuera del recorrido web. Las consultas y páginas leídas quedan fuera del catálogo y la sesión invalida sus referencias al reiniciarse. Para noticias, el kiosco resuelve «hoy», «ayer» y «anteayer» según el calendario de Monterrey y exige evidencia del lugar y día pedidos.

Para verificar con una cuenta propia, prueba una consulta cubierta por un PDF y luego una pregunta pública concreta ausente de los documentos. Abre las citas y coteja las páginas. Si falla el proveedor o no aporta un pasaje suficiente, el kiosco se abstiene. Si falla Ollama al seleccionar, la API informa el error de modelo. Las pruebas automatizadas simulan el proveedor y no consumen créditos. [Pruebas](../../CONTRIBUTING.md#verificacion)
