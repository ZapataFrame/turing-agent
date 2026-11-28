# Consultas rápidas sobre el corpus activo

El 28 de noviembre de 2026 se retiró el retorno anticipado de respuestas web prefijadas del flujo PDF. Los seis botones envían preguntas a la conversación RAG; ubicación deja de llamar directamente al endpoint auxiliar de dirección. Admisión y SIISU usan preguntas sobre el contenido del corpus. El mapa general auxiliar se conserva para las acciones de ubicación existentes.

Las citas mantienen el `source_type` real del documento y el contrato admite `synthetic_demo` con las mismas exigencias de URL y vigencia aplicables a las fuentes públicas. Los mensajes de indisponibilidad de Ollama ya no proponen consultas rápidas como alternativa sin modelo.

El roadmap distingue implementación, entrega documental integrada por PR #23, catálogo local de 38 PDF activos, funciones pendientes y aceptación. Se conserva pendiente la mejora de recuperación de duración y abreviaturas, así como el diagnóstico de embeddings no disponibles. No se declaran completos los milestones ni la instalación definitiva.

Verificación: nueve pruebas de consultas rápidas/recuperación aprobadas; dieciséis de recuperación/comprobación de artefactos aprobadas (con solapamiento entre ambas ejecuciones); diecisiete pruebas de API aprobadas; diez esquemas y 33 casos de contrato aprobados. Sintaxis JavaScript y `git diff --check` correctos. Los casos nuevos comprueban que un catálogo vacío no responde con textos web para ninguno de los seis accesos y que una respuesta selecciona contenido recuperado y preserva su procedencia. Motores simulados en las pruebas; no se declara calidad de respuesta del modelo real por estos resultados.

El supervisor local se reinició para cargar el cambio. No se publicaron commits ni se fusionaron PR durante este incremento.
