# Entrada por micrófono — validación local

Implementación del 3 de diciembre de 2026, según la decisión 0025. Captura y controles migrados de `halo-cortana`; integración adaptada al backend Python y a las sesiones del kiosco. La transcripción llena el borrador y nunca envía la consulta por sí sola.

## Evidencia ejecutada

- `uv sync --project tools/speech-input --locked`: entorno CPython 3.13.15 y dependencias fijadas instalados. Pesos Whisper base de la revisión del manifiesto, copiados desde la instalación de Cortana y comprobados con sus cinco hashes; no se depende de esa carpeta para ejecutar.
- Suite unitaria del kiosco: 119 pruebas correctas. Suite HTTP: 49 pruebas correctas, incluidas reserva, secuencia, origen, formato, máximo de 2 MiB, cancelación por nueva sesión y recuperación tras cancelar. El contrato incluye ejemplos válidos e inválidos de captura y transcripción.
- Pruebas Node migradas de captura y controles: 12 correctas, con el control adaptado a inicio y fin por clic. Incluyen permisos tardíos, liberación de pistas, silencio, límites, cancelación durante reserva/STT, resultados antiguos y teclado.
- `tests/e2e/speech_input.mjs`: correcto en Chromium de Brave, 1366 × 768, dispositivo sintético y motor simulado. Comprueba cancelar por segundo clic durante la creación de sesión, dictar sobre borrador, ninguna consulta automática, pistas detenidas, denegación de permiso y envío explícito. Capturas locales en `runtime/speech-input/`.
- Recorrido `tests/e2e/kiosk.mjs`, con `KIOSK_EXPECT_AVATAR=1`: correcto a 1920 × 1080 y 390 × 844 con personajes LivLiv reales y motores de conversación/voz simulados.
- Ensayo de Whisper real: audio sintético creado con eSpeak NG diciendo «Quiero información sobre ingeniería mecatrónica»; CPU/int8, dos hilos, español. Resultado: «Quiero información sobre ingeniería Mecatrónica.». No usa micrófono humano, no mide precisión general ni latencia de visitantes. Archivo técnico temporal fuera de Git.
- Sintaxis Python/JavaScript, importaciones del producto y `git diff --check`: correctos.

El audio de captura y la transcripción no se escriben a disco. La preparación explícita puede descargar paquetes y pesos; la atención no necesita ese acceso. Permanecen pendientes la calidad con micrófono real, ruido del lugar y aceptación en Windows. No se han añadido servicios cloud, escucha continua ni envío automático. Se requiere reiniciar el servidor que estuviera abierto para cargar rutas y permiso HTTP nuevos.

## Interacción final y verificación para publicación

Un clic inicia y otro termina la grabación. El micrófono muestra un círculo rojo con barras blancas durante la captura; no hay botón adicional de cancelar ni mensajes rutinarios visibles bajo la caja. Esos estados mantienen sus anuncios accesibles; los errores sí son visibles. Escape y la pérdida de foco descartan la captura. El límite de grabación se conserva en 15 segundos. La transcripción se obtiene al terminar; la vista previa incremental mientras se habla no se implementa en este incremento.

Antes de publicar se repitieron `uv sync --locked`, 119 pruebas unitarias, 49 HTTP y 12 de captura/controles Node, todas correctas, además de las importaciones del producto. Los recorridos finales de navegador se registran como evidencia técnica con motores simulados. No se incluyen audio, pesos, entornos ni capturas en el commit.
