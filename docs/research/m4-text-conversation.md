# M4 — Conversación con evidencia y sesión efímera

La consulta y sus últimos turnos completos se transmiten como datos. La recuperación aporta resúmenes con identidad, periodo, vigencia, fuente y segmentos. El prompt delimita su uso. El backend solo acepta selección de segmentos identificados en los candidatos de la solicitud y construye la respuesta y sus referencias. Elegir mal un segmento puede dar una respuesta irrelevante aunque su fuente sea auténtica; lo comprueba la evaluación por caso.

| Alternativa | Coste y operación | Control |
| --- | --- | --- |
| Orquestación directa con JSON Schema | Sin framework RAG adicional. Usa el contrato de salida estructurada de Ollama. Modelo y contexto dominan RAM/VRAM. | Delimitación y validación explícitas. Citas generadas por el backend. |
| Framework RAG con cadena de herramientas | Ayuda a configurar pipelines mayores. Aumenta dependencias y configuración de telemetría. | Permite salida estructurada y retrievers intercambiables. Sigue exigiendo comprobar citas, acciones y cancelación. |

Se implementa la opción directa con extractos para verificar mecánicamente de dónde sale el texto. La recuperación y el modelo pueden fallar de manera independiente. IDs inexistentes, estructura inválida o fallos de servicio devuelven error controlado. La sesión es una máquina de estados en memoria con una solicitud activa, reloj monotónico y barrera de publicación. Un documento recuperado no se carga como instrucción ni desencadena llamadas a herramientas.

Fuentes consultadas el 2026-11-20. [Ollama, salida estructurada](https://docs.ollama.com/capabilities/structured-outputs) y [aiohttp, desconexión del cliente](https://docs.aiohttp.org/en/stable/web_advanced.html#peer-disconnection).
