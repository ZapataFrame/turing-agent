# 0018 — Consulta web opt-in con Tavily

El alcance y los controles de esta decisión se restringen mediante la [decisión 0026](0026-grounded-assistant-and-safety.md): solo orientación UPV admitida; las consultas públicas generales ya no activan búsquedas.

Aceptada el 30 de noviembre de 2026. Tavily Search y Extract amplían la cobertura cuando el catálogo PDF no contiene pasajes, el tipo de dato o el campo académico pedido. Los fallos del índice o de Ollama se informan por separado. Saludos, privacidad y aclaraciones se resuelven localmente.

Search obtiene hasta seis candidatos y Extract lee hasta dos páginas HTTPS públicas por subpregunta. Las preguntas de UPV usan dominios admitidos y el periodo explícito debe aparecer en el contenido. Para noticias se comprueban fecha y lugar. El backend filtra datos personales y credenciales antes de enviar solo la subpregunta pública. Ollama selecciona segmentos del contenido leído.

La clave se configura fuera del JSON de la aplicación. Las citas `public_web` incluyen sitio, URL y fecha de consulta. Sus metadatos viven en la sesión y las páginas quedan fuera del catálogo. El modo conectado depende de red, cuota y disponibilidad de Tavily. [Search](https://docs.tavily.com/documentation/api-reference/endpoint/search) · [Extract](https://docs.tavily.com/documentation/api-reference/endpoint/extract) · [Operación](../operations/tavily-web-search.md)
