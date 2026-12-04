# Procedencia de la entrada de voz

Migración autorizada por el propietario el 3 de diciembre de 2026 desde su proyecto local `halo-cortana`.

- `src/services/voice-input.js` y `voice-input-controls.js`: captura acotada, permisos, pulsación sostenida, liberación de pistas y descarte de resultados tardíos. Se mantienen como módulos sin Vue en `apps/kiosk/` y se adaptan mediante las rutas y sesiones del kiosco. Por petición posterior del usuario, el control pasa de pulsación sostenida a un clic para iniciar y otro para terminar.
- `server/whisper_worker.py` y `voice_protocol.py`: trabajador Python y protocolo binario en memoria. En `apps/backend/` se sustituye el prompt de Cortana por vocabulario UPV; la supervisión se adapta a asyncio y al ciclo de sesión existente. No se migra el servidor Node, el avatar, los comandos ni los proveedores LLM de Cortana. La licencia general del código de ambos proyectos sigue sin definirse; esta migración no atribuye una licencia nueva.
- `tools/stt-model.json`: revisión y hashes del Whisper base convertido por Systran, reutilizados en `model.json`. El README del modelo se conserva con los pesos en `runtime/voices/whisper-base/`. Mantener sus condiciones originales y las de faster-whisper y sus dependencias al redistribuir. Los modelos no se versionan.

El entorno Python 3.13 tiene manifiesto y lockfile propios. Captura y conversación no descargan recursos: el preparador se ejecuta explícitamente. El backend local recibe como máximo 2 MiB; el trabajador limita la decodificación a 16 segundos, usa español, CPU/int8, VAD y dos hilos. El navegador graba hasta 15 segundos y mantiene el audio en memoria. El trabajador se reutiliza durante la ejecución y se termina al cancelar una transcripción o cerrar el servidor.
