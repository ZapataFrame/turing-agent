# Kiosco UPV

Kiosco local para consultas por texto con respuestas por voz sobre la Universidad Politécnica de Victoria. Cita evidencia de los PDF y usa Ollama para seleccionarla. LivLiv muestra el personaje.

El [alcance del prototipo](docs/decisions/0015-prototype-document-corpus.md) permite documentos públicos, aportados por el usuario y elaborados. Su aceptación se basa en coherencia y respuestas respaldadas por el corpus. Los 38 documentos completados se compilan localmente y se importan con un manifiesto explícito del prototipo; las cargas sin procedencia siguen deshabilitadas. La [guía de evaluación](docs/operations/embedding-conversation-handoff.md) describe cómo reproducir el corpus y comprobar recuperación y conversación.

## Arranque diario

Desde la raíz del repositorio:

```fish
./start-kiosk.sh
```

Esta orden arranca o reutiliza **Ollama**, precarga el modelo de respuesta, inicia el **kiosco y la ingesta PDF**, y usa las voces y los avatares ya preparados. Abre [el kiosco](http://127.0.0.1:8765/). Pulsa **Ctrl+C** en la terminal para detener los procesos que inició el supervisor. En Windows usa `uv run --locked --offline python -m deploy.run_kiosk`.

## Configuración local

Copia [`.env.example`](.env.example) a `.env` para personalizar el puerto, el catálogo PDF, Ollama, la voz y el avatar. El lanzador y el servidor leen el archivo al iniciar.

```fish
cp .env.example .env
```

`UPV_KIOSK_REQUEST_TIMEOUT_SECONDS=0` permite procesar consultas sin un tiempo máximo; es el valor predeterminado. Puedes cancelarlas con **Detener**, **Nueva consulta** o **Terminar sesión**.

Las variables exportadas prevalecen sobre `.env`. Los valores vacíos conservan los ajustes de `runtime/kiosk.json` o los valores predeterminados. Si pasas `--config RUTA`, el JSON indicado define los ajustes del kiosco. El [perfil de personajes y voces](config/characters-voices.windows.example.json) configura la galería propia.

Define `UPV_RAG_ADMIN_PASSWORD` con al menos 12 caracteres en tu `.env` local para habilitar la administración. Si prefieres guardar la contraseña en `runtime/admin-password`, deja ese valor vacío y ejecuta `./start-kiosk.sh --set-admin-password`. En Linux protege el archivo con `chmod 600 .env` si guardas la contraseña ahí.

Para buscar en internet cuando falte evidencia en el catálogo PDF, configura `UPV_WEB_SEARCH_ENABLED=true` y `TAVILY_API_KEY` en `.env` y reinicia. Tavily localiza y lee páginas; Ollama sigue interpretando localmente y las respuestas incluyen fuentes web. Viene deshabilitado, requiere conexión y créditos. Consulta la [guía de Tavily](docs/operations/tavily-web-search.md).

## Preparación en un equipo nuevo

Instala `uv`, Ollama, Poppler y Tesseract. Prepara los entornos y los pesos una sola vez:

```fish
uv sync --locked
uv sync --project tools/pdf-ingestion --locked
ollama pull phi4-mini:latest
ollama pull qwen3-embedding:0.6b-q8_0
```

Completa los [recursos de Docling, tokenizador y OCR](docs/operations/local-pdf-rag.md#1-preparar-el-equipo) y la [preparación de voces Piper y avatares LivLiv](docs/operations/local-kiosk.md#galería-y-selector-de-voz). Si ya tienes la galería en `runtime/kiosk-preview.json`, el arranque toma de ahí la presentación y usa el catálogo operativo. Para personalizar todo, usa `runtime/kiosk.json` o `--config RUTA`.

El [perfil de personajes y voces](assets/presentation/README.md) incluye nueve personajes propios y 20 modelos Piper mediante Git LFS. Instala Git LFS y ejecuta `git lfs pull --include="assets/presentation/**"` para recuperar sus binarios. El perfil inicia con Jaguar chibi y ofrece ocho alternativas; conserva las cuatro asociaciones de personaje y voz. Los archivos LivLiv usan nombres legibles como `jaguar-chibi.livliv`, `jaguar-upv.livliv` y `mika-turing.livliv`.

Para una instalación nueva, copia `config/characters-voices.windows.example.json` a `runtime/kiosk.json` y adapta `piper_python` a tu sistema: `tools/neural-voice/.venv/bin/python` en Linux. Si ya tienes configuración propia, traslada únicamente los campos de presentación para conservar tu catálogo PDF y modelo de respuesta. Los ocho personajes de muestra de LivLiv son opcionales y no forman parte de este perfil ni de su arranque diario.

## Agregar conocimiento y probarlo

1. Inicia sesión y elige **Agregar PDF**. Selecciona o arrastra uno o varios documentos públicos. Puedes añadir tema y periodo para el envío.
2. Consulta **Lotes** para seguir el avance. Los PDF con procedencia pública registrada pueden quedar **Disponibles** cuando termine la ingesta. Los PDF sin procedencia registrada quedan **Deshabilitados** y conservan su ficha para revisión.
3. Abre **Documentos** para ver los disponibles, los deshabilitados y los que tienen errores. Desde la ficha puedes consultar el contenido, ajustar tema o periodo y descargar el original.

Las consultas rápidas de carreras, admisión, docentes, Eclass y SIISU consultan los PDF activos. La dirección general del campus usa la ficha pública del Sistema de Información Cultural y ofrece un mapa. El icono **Copiar respuesta** guarda en el portapapeles el texto de la última respuesta. Para probar un PDF recién cargado, pregunta por un dato específico de ese documento y, cuando aplique, indica el año.

Para probar una conversación, pregunta «¿Cuándo abre el registro de aspirantes de admisión de 2026?» y después «¿Y cuándo cierra?». El kiosco usa el trámite y el año de la primera pregunta mientras conserves la sesión. **Nueva consulta** abre una sesión con el contexto limpio.

La base operativa y los PDF viven en `runtime/rag-operational/`. Las copias experimentales, originales descargados, modelos y credenciales se guardan localmente.

- [Operación, modelos y diagnóstico del RAG](docs/operations/local-pdf-rag.md)
- [Preparación opcional de voz y avatares](docs/operations/local-kiosk.md)
- [Arquitectura del catálogo operativo](docs/architecture/unified-knowledge-workflow.md) · [Roadmap](ROADMAP.md) · [Pruebas y contribución](CONTRIBUTING.md)
- [Evaluación de pertinencia y tiempos de respuesta](evaluation/reports/rag-retrieval-validation.md)
- [Evaluación de conversaciones con fuentes](evaluation/reports/rag-conversation-validation.md)
