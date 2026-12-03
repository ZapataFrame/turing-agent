# 0024 — Recuperación de sesión tras recargar

3 de diciembre de 2026. La interfaz perdía su sesión al recargar mientras el servidor conservaba la sesión activa. La siguiente consulta fallaba con `session_conflict`.

La pestaña conserva en `sessionStorage` solo `schema_version`, `kiosk_id`, `session_id` y `generation_epoch`. No almacena preguntas, respuestas ni audio. Tras una recarga, la primera interacción usa el comando existente `new_query` con esos identificadores: el servidor valida la sesión, cancela el trabajo anterior y crea una sesión con contexto limpio. Los identificadores caducados o inválidos se descartan. Los errores transitorios permiten reintentar.

No se reinicia indiscriminadamente el servidor al cargar la página: una pestaña sin identificadores no puede sustituir otra sesión activa. Si el almacenamiento del navegador está bloqueado o la sesión quedó huérfana antes de esta corrección, se conserva el control explícito **Reiniciar kiosco**. El cierre normal y la expiración eliminan los identificadores guardados.

La prueba de navegador verifica una consulta seguida de recarga y nueva consulta, la sustitución del identificador y la ausencia de contenido de conversación en el almacenamiento.
