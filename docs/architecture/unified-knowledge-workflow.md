# Arquitectura del kiosco UPV

```mermaid
flowchart LR
    A["/admin/ o manifiesto LaTeX"] --> I["Trabajador de ingesta PDF"]
    I --> D["Docling · bloques y tablas"]
    D --> O["Tesseract spa · páginas sin texto"]
    D --> E["Ollama · Qwen3 Embedding"]
    O --> E
    E --> K["Catálogo SQLite · originales, FTS5 y vectores"]
    U["/ · consulta escrita"] --> S["Sesión y contexto"]
    S --> G["Seguridad, privacidad, alcance y dato solicitado"]
    G -->|Orientación UPV| R["Recuperación híbrida y campos documentados"]
    G -->|Riesgo personal| H["Apoyo local y recursos verificados"]
    H --> U
    K --> R
    R --> L["Ollama · selección, redacción y verificación"]
    R -->|Campo explícito| V["Validación de citas y respuesta"]
    R -->|Falta de cobertura y opt-in| T["Tavily Search + Extract"]
    T --> L
    L --> V
    S -->|Dirección general| C["Referencia del SIC"]
    C --> V
    V --> U
    V --> KOK["Kokoro ONNX · WAV en memoria"]
    KOK --> LIV["Navegador · audio y avatar LivLiv"]
```

El backend sirve ambas interfaces en loopback. El portal exige autenticación local, origen y CSRF para las operaciones de administración. El trabajador guarda originales por SHA-256 y vincula página, fragmentos, metadatos y modelo de embeddings. Una generación publicada solo contiene versiones activas. Si falla una sustitución, la anterior sigue activa. [Operación del catálogo](../operations/local-pdf-rag.md)

La recuperación general combina BM25 y similitud coseno. Las consultas estructuradas leen campos explícitos con filtros de tema y periodo. La oferta académica y el directorio usan búsquedas léxicas específicas. Para el resto, Ollama selecciona frases numeradas de los pasajes recuperados. El backend valida estructura, dato solicitado, página y vigencia de las referencias. La dirección general usa la ficha del SIC y ofrece un enlace de mapa. [Contratos HTTP](contracts/README.md)

La falta de cobertura produce abstención o activa Tavily si está habilitado. Los fallos de embeddings, índice o selección se informan como errores explícitos. Las citas web son temporales y los pasajes de Tavily quedan fuera del catálogo. [Decisión sobre Tavily](../decisions/0018-tavily-web-fallback.md)

La cobertura distingue la entidad del dato pedido. Los perfiles profesionales y las materias se vinculan al catálogo activo; encontrar una ficha no acredita todos sus campos. El redactor transforma la evidencia en párrafos y pasa controles de IDs, valores y respaldo semántico. Ante una redacción inválida se conserva una salida extractiva legible. La ruta de apoyo local precede al alcance y no transmite mensajes sensibles a Tavily. [Asistente y seguridad](../decisions/0026-grounded-assistant-and-safety.md)

Las guías de trámites recuperan los apartados y sus pasos completos, conservan condiciones, fuentes y periodo, y se presentan sin reformulación del modelo. Costos o requisitos aislados se señalan como cobertura parcial. Las consultas de varios trámites mantienen separados los documentos y plazos. [Guías documentales](../decisions/0027-source-bound-procedure-guides.md)

Una sesión por kiosco conserva un contexto acotado en memoria. Nueva consulta, cierre e inactividad invalidan resultados y referencias temporales. Detener cancela el trabajo activo. Kokoro y el ajuste de tono reciben datos por tubería y comparten el plazo y cancelación de síntesis. Si falla el audio o WebGL, siguen disponibles texto, citas y controles. [Decisión de limpieza](../decisions/0021-kiosk-runtime-cleanup.md)
