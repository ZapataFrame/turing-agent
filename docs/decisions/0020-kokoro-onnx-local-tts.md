# 0020 — Kokoro ONNX y perfiles por personaje

Se incorpora Kokoro-82M mediante `kokoro-onnx` 0.6.1 en un entorno separado con CPython 3.13. Se sintetiza en memoria con fonemización `es-419` y perfiles de estilo y velocidad. La preparación de texto para voz conserva el texto mostrado. Los pesos se descargan y comprueban con SHA-256.

Kokoro-82M se distribuye bajo Apache 2.0 y `kokoro-onnx` bajo MIT. Las condiciones de LivLiv y de los personajes son independientes. La decisión 0021 deja Kokoro como único motor del kiosco. [Preparación](../../README.md#descargar-y-verificar-kokoro) · [Publicación de pesos](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0)
