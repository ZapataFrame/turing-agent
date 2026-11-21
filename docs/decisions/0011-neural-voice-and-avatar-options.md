# 0011 — Voz neuronal local y opciones de avatar

El kiosco hará la síntesis principal con Piper 1.8.0 en un proceso separado y un entorno de dependencias fijado. Se elige Daniela, voz neuronal de español argentino, para la demostración. eSpeak NG permite seguir escuchando si falta Piper o falla la síntesis. Ambas rutas envían texto por stdin y devuelven WAV por stdout. Los pesos se preparan antes de arrancar y quedan fuera de Git.

Piper usa un modelo ONNX y permite conservar el flujo sin conexión. eSpeak NG ofrece menor costo de arranque y voz sintética de reserva. Las voces del navegador dependen de la instalación y del proveedor del sistema, por lo que se descartan para garantizar la ruta local. La validación en Windows y la selección definitiva de acento siguen pendientes.

LivLiv mantiene el personaje separado de la voz. El panel del kiosco permite escoger un paquete autorizado del catálogo local o probar un archivo propio en el navegador. Se conserva la atribución disponible y el archivo de un visitante se descarta al terminar la sesión. El jaguar personalizado requiere un rig preparado en un archivo LivLiv.

Fuentes: [Piper 1.8.0 y licencia del motor](https://pypi.org/project/piper-tts/1.8.0/), [ficha de Daniela y licencia del conjunto de entrenamiento](https://huggingface.co/rhasspy/piper-voices/blob/e9c8a39444359388adaa94255becb37a5a2b8e51/es/es_AR/daniela/high/MODEL_CARD), [API de LivLiv 0.5.1](https://github.com/livliv-dev/player/blob/v0.5.1/API.md).
