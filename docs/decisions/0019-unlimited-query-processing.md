# 0019 — Consultas sin plazo total por defecto

`UPV_KIOSK_REQUEST_TIMEOUT_SECONDS=0` mantiene la consulta abierta hasta recibir un resultado, un error de servicio o una cancelación. Ollama, Tavily y la composición usan ese comportamiento por defecto. Se admite un plazo total positivo explícito. Las operaciones de salud, embeddings, ingesta y síntesis conservan sus límites propios.

Detener, Nueva consulta y Terminar sesión cancelan el trabajo pendiente. La inactividad se pausa durante una operación sin plazo. La reserva de reproducción se libera al recibir el acuse del navegador o al vencer la duración del WAV más cinco segundos. Si se configuró un plazo total, la reserva también queda acotada por ese plazo.
