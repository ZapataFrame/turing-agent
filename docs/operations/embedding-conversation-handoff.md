# Evaluación de embeddings y conversación

Responsable solicitado por el usuario: Eder, `@KirbyStone69`. Esta guía prepara la reproducción del incremento; no acredita que Eder lo haya revisado o aprobado.

## Preparar el corpus del prototipo

Revisar primero `README.md`, `CONTRIBUTING.md` y `docs/operations/local-pdf-rag.md`. Se requieren Ollama, los entornos fijados, los recursos locales de Docling/OCR/tokenizador y, para compilar las fuentes, XeLaTeX con Open Sans y Poppler. Los 38 LaTeX, plantilla y recursos están en `docs/rag-sources/`; los PDF, los modelos y los índices se generan o preparan localmente, no se incluyen en esta PR. Los recursos de presentación versionados requieren Git LFS según su guía.

Desde la raíz, con las dependencias preparadas:

```bash
bash .agents/skills/upv-official-rag-docs/scripts/build_and_verify.sh
python scripts/prepare_prototype_manifest.py
uv run --locked --offline python -m ingestion.pdf_rag_ingest --profile operational --root runtime/rag-eder import-manifest runtime/rag-pdfs/prototype-manifest.jsonl --report runtime/rag-eder/import-report.json
uv run --project tools/pdf-ingestion --locked --offline python -m ingestion.pdf_rag_ingest --profile operational --root runtime/rag-eder worker --document-timeout 600
```

Para la conversación, copiar `config/kiosk.example.json` a un archivo local propio, cambiar `pdf_rag_root` a `runtime/rag-eder` y elegir un puerto libre si ya existe otro kiosco. Conservar las rutas de voz y personajes de la instalación. Iniciar `./start-kiosk.sh --config RUTA_CONFIG_LOCAL`. No sobrescribir `.env`, contraseñas ni configuraciones personales. La carga del modelo de respuesta y el inicio del trabajador pueden tardar; esperar disponibilidad antes de medir.

Las referencias de procedencia son `synthetic_demo`; no convertirlas en publicaciones oficiales. Ninguna prueba requiere entrar a cuentas universitarias ni usar expedientes o conversaciones de visitantes.

## Embeddings y recuperación

Seguimiento existente: issues #20 y #21. El piloto histórico de cuatro PDF y 36 fragmentos está en `evaluation/datasets/pdf-pilot/` y `docs/research/m3-embedding-pilot.md`. Sus comandos están en CONTRIBUTING. Es un ensayo Poppler de desarrollo, no una evaluación del catálogo completo con Docling.

- Registrar corpus y hashes, extractor, fragmentación, modelo/digest/dimensión, configuración, equipo y versiones.
- Separar lectura de campos explícitos, recuperación léxica, vectorial e híbrida. Las respuestas rápidas de campos no miden calidad ni latencia de embeddings o del LLM.
- Diagnosticar por qué el recorrido general ha comunicado `PDF embeddings unavailable; using lexical retrieval`: distinguir arranque, timeout, modelo/digest, recursos y dimensiones. No presentar el fallback como ejecución vectorial correcta.
- Conservar idénticos insumos entre modelos y separar sus índices. Medir evidencia completa y página correcta, no solo nombre de documento; distinguir embedding de consulta, búsqueda y generación, frío/caliente y consumo.
- Preparar casos nuevos reservados antes de ajustar el sistema. Las 22 consultas y doce variantes documentadas durante esta corrección son desarrollo, no reserva independiente.

## Conversación y experiencia de uso

Leer los informes `general-live-check-2026-11-28.md` y `general-retrieval-fix-2026-11-28.md` en `evaluation/reports/`. El primero conserva los fallos previos; el segundo describe la corrección y sus límites. Las medidas HTTP del banco extractivo no incluyen voz ni caracterizan al modelo de 32B.

Probar preguntas nuevas con minúsculas, signos omitidos, tildes, errores, abreviaturas y sinónimos. Incluir carreras distintas, cambios de tema, preguntas múltiples, seguimiento tras no-respuesta, tipos de beca, periodos, conceptos de pago, privacidad y preguntas sin respaldo. Revisar contenido y citas: `answered` no es por sí solo un acierto. Probar también conversación con generación real, voz, cancelación, cambio de personaje, reinicio e inactividad de cinco minutos. El saludo inicial debe coincidir con la presentación del personaje sin iniciar audio por sí solo.

Registrar por caso: pregunta, contexto mínimo técnico, respuesta, fuente/página esperadas y obtenidas, resultado correcto/parcial/fallido, tiempos por etapa, mensaje de error y configuración. Usar preguntas técnicas o datos sintéticos, nunca registrar conversaciones de visitantes.

## Entrega esperada

Publicar un informe reproducible con comandos, resultados, fallos priorizados, límites y la recomendación respaldada. Referenciar la PR y actualizar los issues de seguimiento; no cerrar #20/#21 ni declarar aceptación del producto solo por el piloto o por pruebas automatizadas. La revisión humana y la aceptación en el equipo definitivo siguen siendo pasos separados.
