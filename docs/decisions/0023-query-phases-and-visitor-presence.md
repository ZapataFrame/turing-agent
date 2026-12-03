# 0023 — Fases de consulta y presencia del visitante

2 de diciembre de 2026. La interfaz muestra el estado de ejecución confirmado y renueva la inactividad por actividad real del visitante.

## Fases locales de una consulta

Cada trabajo de consulta mantiene una fase efímera en memoria. Un `ContextVar` limita las notificaciones al trabajo que produce esa respuesta. Se informa revisión inicial, recuperación local, búsqueda web, lectura de fuentes y preparación del resultado. Tavily informa búsqueda únicamente después de validar la consulta y comprobar su configuración, inmediatamente antes de pedir resultados. Las fases no habilitan Tavily, no añaden llamadas a modelos y no modifican selección, corpus o citas.

`POST /api/query-status` valida kiosco, sesión, generación e identificador. Devuelve únicamente la correlación y una fase enumerada, sin preguntas, respuestas, URLs, credenciales ni progreso porcentual. No renueva la sesión. Un trabajo terminado puede indicar `completed` mientras se entrega su resultado; la respuesta final sigue su validación habitual. El cliente consulta cada 750 ms únicamente mientras espera esa consulta y cancela temporizadores y solicitudes al detener, terminar o sustituirla. Los fallos del estado conservan el texto neutral; no se deduce una búsqueda web de una demora ni de que Tavily esté habilitado.

## Actividad e inactividad

El vencimiento confirmado por el servidor sigue siendo la autoridad. Movimiento real del puntero, pulsación, entrada, rueda y toque pueden solicitar `/api/session-activity`. Se filtran eventos no confiables, se agrupan solicitudes y se mantiene una sola renovación pendiente. Foco programático, animaciones, polling y cambios de pestaña no cuentan como actividad. Las respuestas atrasadas no acortan un vencimiento más reciente ni reabren otra sesión o generación.

En los últimos `idle_warning_seconds` (30 por defecto), o la ventana disponible, un diálogo nativo transparente centra «¿Sigues ahí?» sobre la página oscurecida. La cuenta y barra derivan del vencimiento. La actividad cierra el aviso con animación tras confirmar la renovación. Si falla, el aviso conserva el plazo y ofrece reintentar. Entrada y salida duran 380/180 ms, con fondo de 280 ms y movimiento reducido sin animación. La apariencia no añade un fondo opaco al diálogo.

Al vencer se invalidan respuestas pendientes, se detiene voz, se borra contenido y se solicita cerrar la sesión del servidor si aún existe. Se mantiene la política que suspende el vencimiento durante trabajo sin límite de consulta. El diálogo enfoca su encabezado, sin botón ni instrucción visible adicional, conforme al ajuste solicitado. La indicación de cómo continuar se conserva para tecnologías de asistencia. Escape y los demás eventos de actividad permiten renovar sin controles visibles. El texto de cierre se coloca debajo de la barra.

Las pruebas usan proveedores y motores simulados. No acreditan calidad de respuestas, voz perceptiva ni aceptación del equipo Windows.

Ajuste de configuración: el plazo total `idle_timeout_seconds` pasa a 150 s por defecto: 120 s antes del aviso y 30 s de cuenta regresiva. La ventana `idle_warning_seconds` se configura en JSON o con `UPV_KIOSK_IDLE_WARNING_SECONDS`, se valida entre 1 y 300 s y se limita al plazo total. La sesión comunica esa ventana al navegador; clientes anteriores conservan su fallback de 30 s. El vencimiento del servidor y su renovación mantienen la misma semántica.
