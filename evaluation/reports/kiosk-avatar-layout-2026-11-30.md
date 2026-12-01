# Encuadre inferior del asistente

Fecha: 2026-11-30. Implementado y validado localmente; aceptación visual del usuario pendiente.

Se elimina el aviso web solicitado junto con sus referencias JavaScript y las expectativas e2e antiguas. La personalización pasa a la franja superior del escenario, junto al estado. En escritorio el panel se estira hasta el borde inferior de la ventana; en móvil mantiene un escenario propio después de la conversación. La cámara alinea la base del dibujo y amplía un 4 % adicional sobre el escenario más alto; recalcula al redimensionar o cargar otro personaje. Se preservan el diálogo, el retorno de foco y el comportamiento de movimiento reducido.

Se aplicaron find-skills e impeccable/layout sobre el diseño existente. No se instalaron dependencias ni se modificaron paquetes de personajes. El análisis independiente identificó el espacio inferior ocupado por los controles y el centrado del dibujo como causas del efecto de flotación.

Validación:

- `KIOSK_CHROMIUM=/usr/bin/brave KIOSK_EXPECT_AVATAR=1 node tests/e2e/kiosk.mjs`: OK a 1920 × 1080 y 390 × 844; incluye cambio de personaje, diálogo, foco, historial, cancelación, fallo de avatar y fuentes web sin aviso.
- Revisión visual en navegador integrado: Jaguar chibi y Asistente formal en 1280 × 720; Asistente formal en 390 × 844, sin desbordamiento horizontal. Escenario móvil termina en el borde inferior y el botón queda encima.
- Capturas locales: `runtime/browser/avatar-bottom-desktop.png` y `avatar-bottom-mobile.png`.
- `git diff --check`: correcto.
- Detector impeccable: avisos de texto pequeño y tarjetas anidadas preexistentes en el resto de la interfaz; no corresponden a los elementos modificados. El detector no resolvió `/ui.css`, servido desde `apps/shared/ui.css`; se comprobó el resultado renderizado. No se amplió este ajuste a un rediseño del chat.

## Corrección del salto de tamaño al hablar

La regresión del cambio anterior hacía que los avisos en `.status-stack` aumentaran la altura de `.presentation-tools`. Al compartir espacio flexible con el canvas, el aviso reducía el escenario y el reproductor reajustaba su escala. Una prueba antes de la corrección lo reprodujo a 1920 × 1080: el escenario pasó de 1004 px a 961.390625 px de alto al detener la presentación; el borde superior pasó de 76 a 118.609375 px.

La franja de controles ahora conserva 44 px de alto y sus mensajes se muestran con desbordamiento visible, sin comprimir los hijos ni restar espacio al personaje. La escala y el anclaje inferior permanecen independientes de los estados de audio. La primera repetición e2e pasó con igualdad exacta de las medidas del escenario y del canvas antes y después de detener la voz. El detector impeccable sobre la hoja CSS no encontró incidencias y `git diff --check` fue correcto.

La repetición final del recorrido e2e pasó en 1920 × 1080 y 390 × 844. Incluye igualdad de dimensiones durante habla y reposo al cancelar, al terminar naturalmente el audio y en móvil, además de los recorridos existentes de galería, foco y sesiones. No se cambian las animaciones ni los paquetes de personajes.
