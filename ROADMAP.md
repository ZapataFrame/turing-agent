# Roadmap del kiosco UPV

## Implementado

- Guías de trámites vinculadas a secciones y pasos de los PDF activos, con separación de documentos y avisos de cobertura parcial. [Decisión 0027](docs/decisions/0027-source-bound-procedure-guides.md). Los casos técnicos no acreditan vigencia institucional ni completan procedimientos ausentes del corpus.

- Consulta escrita con accesos rápidos, citas PDF y web, historial efímero, copia, mapa del campus, cancelación y sesiones con inactividad.
- Catálogo operativo con 38 fuentes LaTeX reproducibles, ingesta Docling y OCR Tesseract, publicación y retirada desde `/admin/`, recuperación híbrida y selección local con Ollama.
- LivLiv con cuatro personajes propios y personalidades. Kokoro ONNX local con perfiles por personaje. Texto y controles disponibles ante fallos de presentación.
- Tavily opt-in para consultas públicas sin cobertura local. Arranque unificado y configuración común para Linux y Windows. [Arquitectura](docs/architecture/unified-knowledge-workflow.md)

## Verificación técnica en Linux

La limpieza del 1 de diciembre de 2026 verificó las suites unitarias, HTTP y Chromium. En un catálogo aislado, los 38 PDF compilados quedaron activos con Docling y Qwen3. También se verificaron el OCR de un escaneo en español y los cuatro perfiles Kokoro reales. Tavily se probó con respuestas simuladas.

## Entrada por micrófono — 3 de diciembre de 2026

Implementada localmente la [migración STT de Cortana](docs/decisions/0025-local-microphone-input.md): inicio y fin por clic, transcripción local con Whisper, revisión del borrador y envío explícito. Pruebas de captura y HTTP con dispositivos/motores simulados y una frase sintética con Whisper real. La aceptación con micrófono humano, ruido y Windows continúa pendiente.

## Pendiente de aceptación

Implementados el alcance UPV, la cobertura por dato, la redacción con validación y el apoyo local ante riesgos personales; véase la [decisión 0026](docs/decisions/0026-grounded-assistant-and-safety.md). La calidad con modelos reales, la sensibilidad de los controles de riesgo y la latencia requieren evaluación independiente y revisión humana antes del uso final.

- Instalar en el equipo Windows objetivo y verificar arranque, dispositivos de salida, voces, WebGL y uso continuo.
- Evaluar coherencia y cobertura del corpus con un conjunto independiente y revisión humana de respuestas, citas y abstenciones.
- Ampliar orientación interior cuando se disponga de fuentes sobre edificios, destinos y ubicación del kiosco.

Las verificaciones reproducibles están en [CONTRIBUTING](CONTRIBUTING.md). El cierre administrativo de los hitos históricos no certifica aceptación técnica o institucional.
