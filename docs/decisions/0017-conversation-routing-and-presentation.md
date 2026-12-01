# 0017 — Conversación social, composición y presentación local

Fecha: 2026-11-30. Estado: implementada localmente por solicitud del usuario; validación y límites en el informe del incremento.

## Contexto

Los saludos, el nombre del personaje y la charla breve no necesitan fuentes documentales. Las preguntas factuales requieren el catálogo seleccionado. Los iconos de los paquetes LivLiv son insuficientes para las tarjetas y las citas de procedencia apuntaban a archivos LaTeX en GitHub.

## Decisión

- Clasificar localmente las intervenciones sociales completas. No interceptar preguntas mixtas ni convertir una afirmación institucional en un hecho comprobado. El nombre se obtiene del personaje seleccionado.
- Mantener la recuperación y validación de evidencia como condición de una respuesta factual. El modelo puede elegir un plan de composición acotado; el servidor conserva los hechos y las citas, en lugar de aceptar paráfrasis arbitrarias sin verificación.
- Acotar la selección a 35 segundos y la composición a 12 segundos como máximo, reduciendo esta última al tiempo restante de la solicitud y propagando cancelación. Un fallo del motor no demuestra falta de documentos: solo se puede recuperar un extracto sin el selector si cubre inequívocamente el dato solicitado. En otro caso, expresar la imposibilidad temporal de completar la respuesta.
- Conservar la URL de procedencia en el catálogo y añadir a las citas un enlace local al PDF y página. Servir originales únicamente mientras la versión esté activa, sin abrir administración ni exponer rutas del sistema de archivos.
- Usar el cover de mayor resolución para previews, con encuadre superior que preserve la cara. Mantener las muestras oficiales separadas de las derivaciones de personajes propios.
- Alinear los controles administrativos y habilitar la mirada interactiva dentro del escenario tras pulsar, con restauración al salir y respeto de movimiento reducido.

## Consecuencias

No se añade un proveedor cloud al kiosco ni una dependencia de ejecución. La composición cerrada ofrece variación de presentación y estilo, pero conserva deliberadamente las frases factuales verificadas. El control de tiempo reduce esperas y errores; no garantiza disponibilidad continua del hardware o de Ollama.

Los cambios en texturas de personajes propios requieren conservar geometría, alfa y rig, registrar derivación y hashes y verificar el renderizado. La edición visual no cambia la procedencia ni las condiciones originales de los paquetes.

La implementación, pruebas técnicas, validación con motores reales y aceptación humana se registran por separado. No se acredita instalación ni aceptación en el equipo definitivo.
