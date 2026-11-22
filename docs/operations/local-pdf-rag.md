# Operación local del RAG de PDF

El portal administra dos perfiles con catálogos separados. El perfil `operational` publica versiones con una revisión registrada. `experiment` permite inspeccionar candidatos pendientes en forma aislada. La configuración del kiosco solo admite un catálogo operativo.

## 1. Preparar el equipo

Instala uv, Poppler (`pdftotext`, `pdftoppm`), Tesseract y Ollama. Desde la raíz:

```bash
UV_CACHE_DIR=runtime/cache/uv uv sync --locked
UV_CACHE_DIR=runtime/cache/uv uv sync --project tools/pdf-ingestion --locked
ollama pull qwen3-embedding:0.6b-q8_0
ollama list
```

El trabajador usa Python 3.13 con el entorno fijado en `tools/pdf-ingestion`. El portal y el kiosco conservan Python 3.14. Phi-4 Mini se usa para respuesta si la configuración del kiosco lo selecciona. Prepara `phi4-mini:latest` con Ollama si falta y comprueba el digest. Ollama debe escuchar en loopback y ejecutar modelos locales.

La preparación de Docling y el tokenizador requiere conexión. Usando `hf` local, obtener los artefactos públicos de estas revisiones:

```bash
hf download Qwen/Qwen3-Embedding-0.6B tokenizer.json --revision 97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 --local-dir runtime/rag-assets/qwen3-embedding-tokenizer
hf download docling-project/docling-layout-heron --revision 8f39ad3c0b4c58e9c2d2c84a38465abf757272d8 --local-dir runtime/rag-assets/docling-models/docling-project--docling-layout-heron
hf download docling-project/docling-models --revision fc0f2d45e2218ea24bce5045f58a389aed16dc23 --local-dir runtime/rag-assets/docling-models/docling-project--docling-models
```

Coloca `spa.traineddata` y `osd.traineddata` de Tesseract en `runtime/rag-assets/tessdata/`. Comprueba que Tesseract encuentra `spa` al apuntar a ese directorio. El trabajador deshabilita descargas del Hub durante la ingesta y el adaptador solo consulta Ollama en loopback.

## 2. Importar por manifiesto o desde el portal

Usa el perfil de ensayo para los archivos recolectados:

```bash
uv run --locked --offline python -m ingestion.pdf_rag_ingest --profile experiment import-manifest runtime/pdf-collection/manifest.jsonl --report runtime/rag-experiment/import-report.json
uv run --project tools/pdf-ingestion --locked --offline python -m ingestion.pdf_rag_ingest --profile experiment worker
```

Para lanzar el portal del catálogo experimental usa el puerto 8768. Configura `UPV_RAG_ADMIN_PASSWORD` en el entorno con una contraseña propia de 12 caracteres o más antes de iniciarlo. Las credenciales se conservan fuera de Git.

```bash
uv run --locked --offline python -m apps.knowledge_admin.server --profile experiment --port 8768
```

Puedes introducir la contraseña sin dejarla en el historial. En Bash usa `read -rs UPV_RAG_ADMIN_PASSWORD` y después `export UPV_RAG_ADMIN_PASSWORD`. En Fish usa `read -s -x UPV_RAG_ADMIN_PASSWORD`. La variable debe quedar definida en la misma terminal donde inicias el portal.

Para mantenimiento operativo, inicia el portal en 8767 y su trabajador en otra terminal:

```bash
uv run --locked --offline python -m apps.knowledge_admin.server
uv run --project tools/pdf-ingestion --locked --offline python -m ingestion.pdf_rag_ingest worker --watch
```

Abre `http://127.0.0.1:8767` y usa **Agregar PDF**. Puedes cargar varios archivos y editar la procedencia común o por archivo. En **Lotes** aparecen los errores y los reintentos. Abre una versión y compara **Contenido** y **Fragmentos** con la página original. Ajusta los metadatos si es necesario y confirma la procedencia pública, vigencia y revisión. **Aprobar y publicar** habilita la versión. **Retirar del kiosco** la excluye del índice de atención. Las versiones activas se sustituyen subiendo una nueva versión desde su detalle.

## 3. Usar el catálogo operativo en el kiosco

En tu configuración local del kiosco, establece `"pdf_rag_root": "runtime/rag-operational"` y `"top_k": 5`. Inicia el kiosco sin el indicador de demostración. El endpoint de salud informa evidencia disponible cuando el catálogo ya tiene una generación publicada. Las citas incluyen la página y la sección del PDF. Las consultas históricas conservan el periodo publicado.

Para proteger datos y permitir recuperación, guarda el catálogo y sus originales juntos. El método `Store.backup()` crea una copia en un destino nuevo y verifica relaciones y hashes. La restauración técnica se prueba abriendo el destino como el mismo tipo de catálogo. Los archivos bajo `runtime/` se mantienen fuera de Git.

## 4. Verificación experimental

```bash
uv run --locked --offline python -m evaluation.run_pdf_rag --root runtime/rag-experiment --output runtime/rag-experiment/retrieval-evaluation.json
```

La evaluación compara si el PDF y página esperados aparecen entre los candidatos híbridos y léxicos. La lectura de cada pasaje y el ensayo de respuesta son necesarios para acreditar evidencia completa y abstención. Los originales, resultados detallados, base de datos y descargas se conservan localmente.
