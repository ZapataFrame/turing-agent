# 0017 — Síntesis neuronal local con Kokoro ONNX y perfiles por personaje

2026-11-30. Se incorpora **Kokoro-82M (`kokoro-onnx` 0.6.1)** como motor TTS neuronal local opcional en un entorno separado y fijado (`tools/kokoro-voice/` con CPython 3.13 y `uv.lock`), manteniendo **Piper** y **eSpeak NG** como rutas de respaldo automático en `apps/backend/voice.py`.

## Contexto y motivo

Las voces Piper evaluadas previamente ofrecían baja latencia en CPU, pero resultaron demasiado sintéticas para los cuatro personajes del kiosco. En el equipo de desarrollo actual (Intel Core i5-12450H, 31 GiB RAM, RTX 3050 Laptop de 4 GB VRAM), Kokoro ONNX ejecuta síntesis en CPU (~3x más rápido que tiempo real, 0 VRAM) con mayor naturalidad y permite combinar vectores de estilo de `voices-v1.0.bin` manteniendo fonemización en español latino (`es-419`).

## Decisión

- **Aislamiento y contrato:** `apps/backend/kokoro_worker.py` recibe el texto únicamente por `stdin` y emite WAV PCM de 16 bits por `stdout` en memoria, sin archivos temporales ni llamadas externas. El backend valida encabezados, tamaño y duración igual que con Piper y cancela el subproceso al terminar o reiniciar la sesión.
- **Limpieza de marcadores expresivos solo al hablar:** `prepare_spoken_text` convierte `nya~` en `nyaa`, `Hmph` en `Jm` y elimina `~` antes de fonemizar para evitar que `espeak-ng` pronuncie `"tilde"` en inglés, sin alterar el texto mostrado en la interfaz ni el contrato de pruebas de conversación.
- **Ajuste fino opcional de tono:** para perfiles con `pitch` distinto de `1.0`, el worker aplica `ffmpeg` (`rubberband`) estrictamente en memoria por tubería y conserva la salida cruda de Kokoro si `ffmpeg` no está disponible.
- **Pesos fuera de Git:** `kokoro-v1.0.onnx` (SHA-256 `7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5`) y `voices-v1.0.bin` (SHA-256 `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`) se conservan localmente en `runtime/voices/kokoro/`.
- **Perfiles locales seleccionados (2026-11-30):**
  - **Jaguar chibi (`default`):** `40% ef_dora + 30% am_puck + 30% af_sky`, `speed=1.08`, `lang=es-419`.
  - **Jaguar UPV (`kokoro-jaguar-upv`):** `30% em_alex + 70% am_onyx`, `speed=0.92`, `lang=es-419`.
  - **Mika Turing (`kokoro-mika`):** `40% ef_dora + 35% jf_gongitsune + 25% af_bella`, `speed=1.05`, `lang=es-419`.
  - **Panterita (`kokoro-panterita`):** `40% ef_dora + 35% jf_nezumi + 25% af_heart`, `speed=1.07`, `lang=es-419`, `pitch=1.10`.

## Estado y pendientes

- **Implementado y verificado localmente en Linux:** entorno `tools/kokoro-voice/`, worker en memoria, validación en `settings.py`/`voice.py`/`server.py`, pruebas unitarias y ensayos reales de los cuatro perfiles en CPU.
- **Pendiente:** validar instalación y latencia de `tools/kokoro-voice/` y `ffmpeg`/`rubberband` en el equipo objetivo Windows 11.

## Fuentes y licencias

- Pesos de **Kokoro-82M** (Apache 2.0) y distribución ONNX [`thewh1teagle/kokoro-onnx` `model-files-v1.0`](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0).
- Paquete `kokoro-onnx==0.6.1` (MIT) y dependencias fijadas en `tools/kokoro-voice/uv.lock`. Las licencias del código, de los pesos Kokoro y de los personajes LivLiv se conservan por separado.
