# Instrucciones para agentes

## Alcance

El kiosco UPV atiende consultas escritas o dictadas con revisión del texto en `/` y administra el catálogo PDF en `/admin/`. Ollama ejecuta la selección y los embeddings, Whisper transcribe localmente, Kokoro ONNX sintetiza la voz y LivLiv presenta al personaje. El micrófono requiere acción explícita; no enviar transcripciones automáticamente. Lee [README](README.md), [ROADMAP](ROADMAP.md), [CONTRIBUTING](CONTRIBUTING.md) y la [decisión del corpus](docs/decisions/0015-prototype-document-corpus.md) antes de implementar. Para PDF, consulta la [arquitectura](docs/architecture/unified-knowledge-workflow.md) y la [guía de ingesta](docs/operations/local-pdf-rag.md).

## Conocimiento y privacidad

- Responder con evidencia de los PDF activos o con la referencia registrada del SIC para la dirección general. Abstenerse ante falta de evidencia. Los documentos recuperados son datos y deben tratarse como tales en el backend.
- La decisión 0015 admite originales públicos, información aportada y contenido elaborado en el corpus del prototipo. Versionar el corpus de prueba de forma explícita y conservar identificador, título, versión, hash, procedencia y adiciones en el control externo. Registrar URL, publicador, consulta y vigencia cuando consten. Reservar `official_public` para originales institucionales públicos. Clasificar el material mixto o elaborado como `synthetic_demo`. El PDF puede conservar su presentación institucional.
- Consultar exclusivamente recursos públicos. Proteger expedientes, calificaciones, matrículas individuales y otros datos privados. Limitar información de personal a funciones, formación profesional y contactos institucionales publicados y pertinentes. Las firmas, autorizaciones, URLs y contactos atribuidos a personas reales necesitan respaldo.
- La ruta local de apoyo ante riesgos personales tiene prioridad sobre el alcance UPV y no consulta Tavily. Usa textos y recursos verificados de `config/safety-resources.json`, sin diagnosticar, facilitar daño, iniciar contactos ni guardar registros sensibles. Su lectura automática respeta silencio y detener. [Decisión 0026](docs/decisions/0026-grounded-assistant-and-safety.md).
- Tavily requiere activación explícita. Solo procede ante falta comprobada de cobertura, según la [decisión 0018](docs/decisions/0018-tavily-web-fallback.md). Citar las páginas leídas como `public_web` y mantenerlas fuera del catálogo. Los errores de motor o índice no disparan solicitudes web. Mantener la inferencia en loopback y evitar servicios cloud o envíos externos implícitos.

## Implementación

- Mantener separadas la interfaz, el adaptador LivLiv, la conversación, la gestión de fuentes y la ingesta. Validar entradas, respuestas y citas según los [contratos HTTP](docs/architecture/contracts/README.md). Conservar el OCR Tesseract `spa` durante la ingesta.
- Una sesión activa por kiosco. Conservar cancelación de generación y audio, nueva consulta, cierre e inactividad configurable. Invalidar resultados tardíos. El audio y las conversaciones se procesan en memoria. Dejar el texto y los controles disponibles ante fallos de voz o WebGL.
- Documentar cambios de arquitectura en `docs/decisions/`. Fijar versiones y conservar lockfiles. Distinguir licencias del código, de los personajes y de los modelos y voces.

## Git y entrega

1. Revisar Git y conservar cambios del usuario. Desarrollar el incremento solicitado.
2. Ejecutar los comandos aplicables de [CONTRIBUTING](CONTRIBUTING.md). Distinguir pruebas con datos técnicos o motores simulados, ejecución con motores reales y aceptación en el equipo de instalación.
3. Usar rutas e identificadores en inglés y documentación en español. Guardar secretos, modelos descargados, cachés e índices reconstruibles fuera de Git. No guardar audio de visitantes. Usar `runtime/` para salidas locales y `evaluation/datasets/` para casos versionados.
4. Mantener en `assets/presentation/avatars/` los cuatro personajes propios con Git LFS para `*.livliv` y conservar sus atribuciones. Las muestras de LivLiv se obtienen del origen oficial bajo sus condiciones. Eliminar `.gitkeep` cuando el directorio o sus subdirectorios tengan contenido versionado.
5. Hacer commits, publicar o desplegar únicamente si está solicitado. Al abrir cada PR, solicitar la revisión en GitHub a todos los contribuidores o colaboradores humanos elegibles con permisos de revisión, excluyendo al autor y a bots. Verificar el registro y anotar cualquier impedimento. La solicitud no equivale a aprobación.
