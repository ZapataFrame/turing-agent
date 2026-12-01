# 0021 — Unificar el runtime del kiosco

1 de diciembre de 2026. Kokoro ONNX es el único motor de síntesis. Se retiran Piper, eSpeak NG como motor de audio, la transcripción STT, el corpus JSON de M1 y los perfiles de ensayo obsoletos. La fonemización de Kokoro, los perfiles LivLiv y la interfaz escrita se conservan. Un perfil con ajuste de tono necesita FFmpeg con `rubberband`.

La búsqueda general requiere tanto FTS5 como embeddings compatibles. Los campos documentados mantienen su lectura directa. Los fallos de recuperación o selección se notifican como errores, y el kiosco se abstiene ante falta de evidencia. Se conservan explícitamente el OCR Tesseract `spa` durante la ingesta y la consulta web opt-in mediante Tavily ante faltas de cobertura.

Los contratos se validan en el entorno del kiosco y el único perfil de ejemplo incorpora catálogo operativo, galería y `request_timeout_seconds: 0`. Los perfiles locales antiguos se actualizan con el ejemplo. [Operación](../operations/local-kiosk.md)
