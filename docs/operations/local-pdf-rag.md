# Operación local del RAG de PDF

El kiosco sirve la consulta en `/` y el acceso administrativo en `/admin/`, con un solo catálogo operativo. La colección experimental se conserva para las herramientas de evaluación por línea de comandos.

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

Si Docling agota el presupuesto de 180 segundos en un PDF, puede guardar una extracción parcial. Revisa el aviso y coteja las tablas con el original. Para dar más tiempo a los trabajos pendientes, reinicia el trabajador con `worker --document-timeout 600` cuando se haya detenido la instancia anterior. El cambio afecta a los trabajos pendientes, y los resultados parciales guardados conservan su diagnóstico.

Inicia el kiosco y el trabajador con el mismo comando:

```fish
./start-kiosk.sh
```

En el primer arranque puedes añadir `--set-admin-password`. La contraseña se guarda localmente y los siguientes arranques la reutilizan. El supervisor arranca o reutiliza Ollama y precarga el modelo de respuesta. Consulta el [arranque diario](../../README.md#arranque-diario).

Abre `http://127.0.0.1:8765/` y pulsa **Administración**. En **Agregar PDF** puedes seleccionar o arrastrar archivos y revisar su tamaño antes de enviarlos. El tema y el periodo son opcionales y se aplican al envío. En **Lotes** aparecen el progreso y los errores. **Documentos** ofrece vistas para disponibles, con errores y deshabilitados.

Si los bytes coinciden con un PDF ya registrado, el lote enlaza su ficha. Un PDF nuevo sin procedencia pública registrada queda deshabilitado al completar la extracción y vectorización. Sigue disponible para consultar su original y sus fragmentos desde la administración. Para incorporar la procedencia, usa la publicación oficial verificada y su manifiesto. Copia el SHA-256 desde **Ver registro y procedencia** e importa solo esa entrada cuando termine la carga:

```bash
uv run --locked --offline python -m ingestion.pdf_rag_ingest --profile operational import-manifest RUTA_MANIFIESTO --sha256 SHA256_DEL_PDF
```

El manifiesto debe incluir el PDF verificado mediante `local_path`, `sha256`, `source_url`, `publisher`, `source_type: official_public` y `retrieved_at`. La ruta local es relativa al manifiesto. Si usas otro catálogo, añade `--root RUTA_CATALOGO` antes de `import-manifest`. La importación liga la procedencia por hash y el trabajador publica cuando termina el procesamiento completo. Una extracción parcial queda **Con error** y su diagnóstico aparece en el lote.

Puedes cambiar el tema desde la ficha. Cambiar el periodo vuelve a procesar el PDF. Usa **Agregar versión** para preparar una sustitución y **Deshabilitar en el kiosco** para retirar una versión de las consultas.

## 3. Verificar el catálogo operativo

Consulta `http://127.0.0.1:8765/api/health` para comprobar la disponibilidad de evidencia y Ollama. Si una consulta falla, busca primero la fuente en **Administración → Documentos → Disponibles**. Abre el original y compáralo con los fragmentos de la ficha para distinguir falta de cobertura y errores de extracción. Prueba una pregunta respaldada, una sobre otra convocatoria y otra que requiera información vigente. Abre la cita para comprobar el pasaje y el ciclo.

Las consultas generales de los accesos rápidos usan [referencias oficiales versionadas](../../config/kiosk-references.json). Para verificar un PDF nuevo, pregunta por un dato que aparezca en ese documento. Si el origen es una convocatoria con plazo vencido, registra el periodo y la vigencia histórica. Si la universidad aloja un PDF emitido por otra institución, registra la entidad que lo publicó y comprueba a qué institución aplica.

Para proteger datos y permitir recuperación, guarda el catálogo y sus originales juntos. El método `Store.backup()` crea una copia en un destino nuevo y verifica relaciones y hashes. La restauración técnica se prueba abriendo el destino como el mismo tipo de catálogo. Los archivos bajo `runtime/` se mantienen fuera de Git.

## 4. Verificación experimental

```bash
uv run --locked --offline python -m evaluation.run_pdf_rag --root runtime/rag-experiment --output runtime/rag-experiment/retrieval-evaluation.json
```

La evaluación compara si el PDF y página esperados aparecen entre los candidatos híbridos y léxicos. La lectura de cada pasaje y el ensayo de respuesta son necesarios para acreditar evidencia completa y abstención. Los originales, resultados detallados, base de datos y descargas se conservan localmente.
