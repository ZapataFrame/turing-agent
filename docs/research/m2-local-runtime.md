# M2 — Entorno local de ejecución

Comparación inicial del 2026-11-20. El equipo disponible para desarrollo es Linux con Ryzen 7 7730U, 16 CPU lógicas, 14 GiB de RAM visibles y gráfica AMD Barcelo integrada. El equipo candidato del kiosco tiene Windows 11 y RTX 4060 Ti de 8 GB. Las mediciones en desarrollo describen ese equipo únicamente.

El navegador envía JSON al backend en el mismo origen. Un cliente HTTP asíncrono espera el resultado de Ollama en loopback y puede cerrar la conexión al cancelar. Ollama usa tokens y una ventana de contexto para prompt, evidencia y respuesta. La cuantización reduce la memoria de los pesos; el contexto añade su propio consumo y una transferencia parcial a CPU puede cambiar la latencia. Una GPU de 8 GB debe compartir recursos con la voz, el navegador y el avatar.

| Alternativa | Contratos y mantenimiento | Recursos y operación |
| --- | --- | --- |
| aiohttp con HTML/CSS/JS nativos | Un servidor y cliente asíncronos. Reutiliza JSON Schema de M1. Los módulos de interfaz se sirven directamente. | Sin bundler ni segunda instalación. Hay ruedas CPython para Windows. Español depende del modelo y de la interfaz. |
| FastAPI/ASGI con Vite + TypeScript | Tipado y documentación automática, compilación y soporte de componentes. Adaptar los esquemas existentes o mantener ambos. | Añade un servidor ASGI, cliente HTTP y cadena Node. Windows y operación local posibles con preparación previa. |

Licencias de herramientas: CPython PSF, aiohttp Apache-2.0, FastAPI MIT, Vite MIT. RAM/VRAM conjunta y funcionamiento en Windows pendientes. Se adopta aiohttp para reutilizar los contratos y probar cancelación con un solo ciclo de eventos. El ensayo de modelos se registra por separado.

Fuentes consultadas el 2026-11-20. [aiohttp 3.14.5](https://pypi.org/project/aiohttp/3.14.5/), [FastAPI](https://fastapi.tiangolo.com/alternatives/), [Vite](https://vite.dev/guide/), [API de chat de Ollama](https://docs.ollama.com/api/chat).
