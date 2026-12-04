# 0025 — Entrada por micrófono con revisión del texto

3 de diciembre de 2026. Aceptada por solicitud explícita del usuario: migrar la entrada de voz de `halo-cortana` con el flujo **hablar → transcribir en la caja → revisar → enviar**. Amplía la decisión 0014; no introduce escucha continua ni envío automático.

El navegador solicita permiso solo al pulsar el botón, detiene la lectura antes de abrir el micrófono y apaga las pistas con una segunda pulsación o al alcanzar el límite de grabación. Whisper base, con faster-whisper, transcribe localmente en un entorno Python 3.13 aislado; Ollama, Kokoro y LivLiv conservan sus funciones. El resultado se incorpora al borrador sin invocar el RAG. Si excede el límite se conserva el borrador anterior. No se conserva audio ni transcripción fuera del borrador en memoria de la página.

La reserva de captura usa la sesión y época existentes, un identificador por captura y un plazo de 50 segundos. Durante ella no se ejecuta otra consulta ni lectura. Cancelar, nueva consulta, cerrar sesión, recargar o perder el foco descarta los resultados y libera pistas y trabajo. La transcripción tiene un límite de tiempo propio y el trabajador se termina al cancelarla. Los errores permiten seguir escribiendo.

El permiso HTTP cambia a `microphone=(self)`; no habilita cámara ni captura automática. Las rutas validan origen local, correlación, formato y tamaño antes de transcribir. Los pesos se preparan explícitamente con revisión y hashes fijados y no se descargan durante la conversación. [Procedencia](../../tools/speech-input/PROVENANCE.md).

La validación distingue pruebas simuladas, una frase de voz sintética con Whisper real y la futura aceptación con micrófono humano, ruido y equipo Windows. No se declara esa aceptación por pasar pruebas técnicas.
