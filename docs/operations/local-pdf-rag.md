# Operación del catálogo PDF

El servidor y el trabajador comparten el catálogo SQLite y sus originales. El directorio predeterminado es `runtime/rag-operational/`. Para pruebas aisladas, crea otro catálogo con `--root RUTA` en la CLI de ingesta y el mismo `pdf_rag_root` en el JSON del kiosco.

## Preparar los artefactos de ingesta

Con el CLI `hf` de Hugging Face instalado, descarga las revisiones usadas por el trabajador.

```bash
hf download Qwen/Qwen3-Embedding-0.6B tokenizer.json --revision 97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 --local-dir runtime/rag-assets/qwen3-embedding-tokenizer
hf download docling-project/docling-layout-heron --revision 8f39ad3c0b4c58e9c2d2c84a38465abf757272d8 --local-dir runtime/rag-assets/docling-models/docling-project--docling-layout-heron
hf download docling-project/docling-models --revision fc0f2d45e2218ea24bce5045f58a389aed16dc23 --local-dir runtime/rag-assets/docling-models/docling-project--docling-models
```

Coloca `spa.traineddata` y `osd.traineddata` de Tesseract en `runtime/rag-assets/tessdata/` y verifica ambos con `tesseract --tessdata-dir runtime/rag-assets/tessdata --list-langs`. Puedes copiarlos de la instalación local o del repositorio oficial de datos. El trabajador usa esos recursos locales, deshabilita las descargas del Hub durante la ingesta y consulta Ollama en loopback. [Datos de Tesseract](https://github.com/tesseract-ocr/tessdata)

## Importar, revisar y retirar

1. Compila e importa el corpus con los comandos de la [guía manual](manual-installation.md#compilar-e-importar-el-corpus). Abre `/admin/`, inicia sesión y comprueba el lote.
2. Para otros PDF, usa **Agregar PDF** para cargar archivos y asignar tema y periodo. **Lotes** muestra progreso, duplicados y errores. **Documentos** permite abrir el original y examinar los fragmentos de cada página.
3. Los archivos sin procedencia quedan deshabilitados. Para registrar un original institucional, crea un manifiesto JSONL con `local_path` (relativo al manifiesto), `sha256`, `source_url`, `publisher`, `source_type: official_public` y `retrieved_at`. Incluye vigencia y periodo cuando estén respaldados. Si el original ya está cargado, usa `import-manifest RUTA --sha256 HASH` para vincular su ficha.
4. El corpus compilado registra `synthetic_demo` y el alcance `0015-prototype-document-corpus`. La publicación requiere procedencia admitida, extracción completa y embeddings compatibles. Usa **Agregar versión** para una sustitución. Usa **Deshabilitar en el kiosco** para retirar su evidencia.

## Diagnóstico y recuperación

- Docling extrae bloques y tablas con sus páginas. Si Poppler detecta una capa de texto escasa, las páginas sin contenido extraído pasan por Tesseract `spa`. El lote registra OCR, páginas faltantes y extracción parcial. Verifica tablas y OCR contra el original. Si Docling supera el presupuesto por documento, puedes ejecutar el trabajador separado con `worker --document-timeout 600` tras detener la instancia anterior.
- `/api/health` informa si existe una generación activa y si el modelo de respuesta está listo. Una consulta general necesita embeddings coherentes con nombre, digest, dimensión y configuración del catálogo. Si cambian, prepara un catálogo aislado con los originales y sus manifiestos y reindexa antes de cambiar de ruta.
- El cliente de embeddings se reutiliza, pero comprueba el digest instalado antes de cada nueva consulta general. Un cambio de identidad invalida la caché y produce un error explícito; no activa la búsqueda web.
- Si un dato falta, revisa si el PDF está disponible, si se extrajo su página y si el periodo coincide. Comprueba una respuesta con cita y una consulta sin evidencia.
- `Store.backup()` guarda SQLite y sus originales juntos, verifica integridad y hashes y requiere un directorio nuevo. Para restaurar, señala la carpeta resultante como catálogo operativo.

Para vincular procedencia a una carga del portal, usa el SHA-256 de su ficha.

```bash
uv run --locked --offline python -m ingestion.pdf_rag_ingest import-manifest RUTA_MANIFIESTO --sha256 SHA256_DEL_PDF
```
