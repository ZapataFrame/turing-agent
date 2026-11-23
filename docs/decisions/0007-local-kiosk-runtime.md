# 0007 — Runtime local del kiosco

2026-11-20. Se elige CPython 3.14.9 con uv 0.13.6 y aiohttp 3.14.5. La interfaz inicial utiliza módulos de navegador nativos servidos por el backend. Se conservan los esquemas de M1 como contrato de mensajes. El backend y Ollama escuchan en loopback. El cliente HTTP local ignora proxies y redirecciones. No hay descargas durante la atención.

FastAPI con servidor ASGI y Vite son evoluciones posibles si el tamaño del proyecto las justifica. aiohttp reúne servidor y cliente cancelable en un entorno fijado, y la decisión reduce instalación en el equipo objetivo. Validación de esquemas, límites de mensajes y correlación siguen siendo responsabilidad del backend.

La [investigación](../research/m2-local-runtime.md) describe el equipo disponible y las alternativas. La elección de un modelo para ensayos no acredita rendimiento conjunto ni aprobación del equipo final.

El valor inicial configurable para desarrollo es `phi4-mini:latest`, cuantización Q4_K_M, contexto 4096, temperatura 0 y un máximo de 128 tokens de salida estructurada. El digest observado y la comparación en CPU constan en el [ensayo](../research/m2-ollama.md). La menor huella y latencia justifican probarlo primero. La selección en el equipo final queda pendiente.
