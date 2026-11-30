# 0019 — Procesamiento de consultas sin límite de tiempo

Fecha: 2026-11-30. Estado: solicitado explícitamente por el usuario e implementado localmente.

## Decisión

Las consultas del kiosco no se interrumpen por duración. Se retiran los presupuestos de selección local/web, el plazo compartido del respaldo Tavily, sus plazos HTTP/DNS locales y el presupuesto de composición. No se envía el timeout de extracción impuesto por el kiosco a Tavily. Los límites propios del proveedor y los errores de conexión siguen perteneciendo al servicio externo.

`UPV_KIOSK_REQUEST_TIMEOUT_SECONDS=0` es el valor predeterminado y significa sin plazo total ni plazo de Ollama. El adaptador y las sesiones aceptan todavía valores positivos explícitos para compatibilidad y pruebas, sin imponerlos por defecto. La configuración local también usa 0.

Detener, Nueva consulta y Terminar sesión conservan cancelación e invalidación de respuestas. La expiración por inactividad se pausa durante una operación sin plazo y vuelve a contar al completarla. El navegador tampoco cierra la sesión mientras espera. La reproducción sin plazo se libera mediante su confirmación de fin; el encabezado interno de tiempo restante usa -1 para indicar ausencia de plazo.

Se mantienen los controles de contenido, tamaño, privacidad y citas. Esta decisión sustituye los tiempos de procesamiento de la decisión 0018 y los presupuestos de composición de 0017. No modifica el procesamiento de documentos ni los controles de salud del supervisor.
