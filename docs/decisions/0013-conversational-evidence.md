# 0013 — Selección acotada de evidencia

El backend delimita pasajes y numera frases. Phi-4 Mini devuelve el estado y los identificadores seleccionados. El backend reconstruye la respuesta a partir del texto fuente, conserva página y vigencia y exige evidencia del tipo de dato solicitado. Los campos estructurados se leen directamente. Los documentos y las preguntas son datos. Los fallos del selector se informan como errores de servicio. [Flujo y contratos](../architecture/unified-knowledge-workflow.md)
