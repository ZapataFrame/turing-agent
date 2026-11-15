# Roadmap

Las casillas representan entregables comprobados, no estimaciones ni promesas de rendimiento.

## 0. Base del proyecto

- [x] Confirmar kiosco, LivLiv Player y Ollama.
- [x] Acordar corpus sintético temporal.
- [x] Aprobar estructura, crear directorios y reglas Git.
- [x] Redactar README, AGENTS y CONTRIBUTING.
- [ ] Definir hardware, sistema operativo, pantalla y entorno acústico.
- [ ] Definir alcance de preguntas y condiciones offline.
- [ ] Elegir avatar y verificar derechos.

## 1. Contratos y corpus sintético

- [ ] Crear corpus pequeño y coherente con metadatos de simulación.
- [ ] Definir contratos de consulta, respuesta, citas, sesión y cancelación.
- [ ] Preparar casos con respuesta, sin evidencia, ambiguos y contradictorios.
- [ ] Registrar decisiones del stack y modelo Ollama con versión/cuántización.

Aceptación: documentos e identificadores únicos; referencias resolubles; separación de contenido sintético y oficial; casos esperados revisados.

## 2. RAG por texto con Ollama

- [ ] Implementar ingesta reproducible e índice reconstruible.
- [ ] Recuperar documentos, generar con evidencia y abstenerse si falta.
- [ ] Validar referencias y tratar documentos como datos sin autoridad de instrucciones.
- [ ] Comparar recuperación base e híbrida antes de añadir complejidad.

Aceptación: consultas de referencia correctas para el corpus; ausencia de evidencia produce abstención; citas pertenecen a documentos recuperados. Reportar resultados medidos, sin prometer umbrales todavía.

## 3. Voz y personaje

- [ ] Medir STT y TTS locales con español y vocabulario UPV.
- [ ] Integrar micrófono, transcripción visible, síntesis y LivLiv.
- [ ] Implementar detener respuesta y cancelación del trabajo pendiente.
- [ ] Ofrecer alternativa por texto cuando falle voz o avatar.

Aceptación: consulta completa en el hardware real; medir transcripción, primera respuesta audible y duración total; probar silencio, ruido y micrófono desconectado.

## 4. Operación del kiosco

- [ ] Nueva consulta, reinicio por inactividad y limpieza de contexto.
- [ ] Arranque automático, estados de salud y recuperación de servicios.
- [ ] Administración separada del acceso de visitantes.
- [ ] Documentar retención de datos y configurar recursos locales.

Aceptación: visitante nuevo no ve ni envía contexto anterior; reiniciar durante una respuesta impide audio tardío; reiniciar equipo recupera el servicio. Si se acuerda offline, probar desde arranque sin Internet y verificar conexiones externas.

## 5. Validación y evolución

- [ ] Evaluación reproducible con versión de corpus, modelos y configuración.
- [ ] Pruebas en la pantalla real: lectura, tacto/teclado, audio y fallos.
- [ ] Registrar límites conocidos y revisión humana del prototipo.
- [ ] Sustituir corpus sintético por fuentes oficiales cuando se solicite.

La transición a datos oficiales requiere registro de fuentes, vigencia, revisión, política de datos personales, reindexación y evaluación nuevas. Una prueba sintética no acredita exactitud sobre la universidad real.
