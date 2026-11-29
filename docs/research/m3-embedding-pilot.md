# M3 — Comparación piloto de embeddings

Protocolo preparado el 2026-11-23, America/Monterrey, antes de medir. Seguimiento: [M3-R2 #20](https://github.com/ZapataFrame/turing-agent/issues/20), [M3-06 #21](https://github.com/ZapataFrame/turing-agent/issues/21) y [milestone M3](https://github.com/ZapataFrame/turing-agent/milestone/2). No cierra revisión humana de M1 ni integra cambios del piloto en main.

## Pregunta y fundamentos

Un embedding representa el texto como un vector. La similitud coseno ordena fragmentos por cercanía; no confirma la veracidad, vigencia o suficiencia de una respuesta. BM25 aporta coincidencias de palabras. La fusión recíproca de rankings (RRF) combina posiciones sin suponer que las puntuaciones de ambos métodos sean comparables. Ejemplo: una pregunta por el correo personal requerido en 2025 debe recuperar el fragmento de esa convocatoria, no solo otra página que mencione correo.

Se comparará el modelo ya configurado en el proyecto con una alternativa multilingüe, conservando los mismos originales, texto, fragmentos, preguntas, top-k y filtros. La entrada es la instantánea Poppler del piloto; la salida son rankings y métricas, sin invocar el LLM de conversación ni el catálogo operativo.

## Alternativas y recursos

| Configuración | Motivo | Recursos y límites |
| --- | --- | --- |
| BM25 FTS5 | Base sin pesos ni inferencia | CPU local, extensión FTS5 requerida. No representa sinónimos por sí sola. |
| Qwen3 Embedding 0.6B Q8_0 | Referencia actual del proyecto; multilingüe | Descarga publicada ~639 MB, 1,024 dimensiones; licencia Apache-2.0. RAM/VRAM y latencia se medirán aquí. |
| BGE-M3 567M FP16, solo vector denso | Alternativa multilingüe de tamaño razonable para este equipo | Descarga publicada ~1.2 GB, 1,024 dimensiones; licencia MIT. No se evalúan su salida dispersa nativa ni multivectores. |

Ambos se sirven mediante Ollama en loopback; no se incorporan proveedores cloud ni nuevas dependencias Python. El almacenamiento del experimento será JSON y FTS5 temporal, separado de SQLite operativo. Windows y ejecución conjunta con STT/TTS/avatar quedan pendientes. No se presupone que el mayor archivo rinda mejor. Tampoco se migrará a Qdrant para este experimento.

## Condiciones congeladas

- Usar cuatro originales y los 16 casos del piloto, verificando hashes de fuentes, casos y las 18 páginas. Los 12 positivos son desarrollo y los cuatro controles carecen de evidencia positiva; no constituyen una reserva nueva.
- Usar ventanas de **180 palabras con solapamiento de 40**, sin cruzar página, con título y periodo como prefijo. Son palabras separadas por espacios, no tokens del modelo. Verificar que cada cita de prueba quede completa en algún fragmento. Guardar el JSON exacto y su hash antes de medir.
- Es un ensayo de texto Poppler, no una evaluación de extracción o fragmentación Docling del producto. Se excluyen las preguntas de tablas que dependan de columnas y los calendarios pendientes. La extrapolación al catálogo completo requiere un segundo ensayo con fragmentación del producto.
- Mantener top-5; vector exacto por coseno de vectores normalizados, BM25 FTS5 y RRF con constante 60 sobre hasta 20 candidatos por rama. Filtrar por años explícitos de la pregunta contra el periodo declarado de la fuente, igual para todos. No se usa conocimiento del documento esperado para filtrar.
- Qwen usa la instrucción de consulta en inglés del proyecto (`Instruct: ... Query: ...`); BGE-M3 recibe la pregunta sin prefijo, según su ficha. Los pasajes son idénticos y no llevan instrucciones. Comparar recetas correctas por modelo, no imponer el prefijo de Qwen a BGE. Contexto solicitado 2,048, sin truncamiento y lotes acotados.
- Registrar modelo/digest, cuantización, versión Ollama y licencia local. Descargar y cargar un modelo a la vez. Medir una consulta de arranque tras descarga de memoria y tres pasadas calientes de todas las preguntas, además del coste de vectorizar documentos. Guardar memoria residente reportada por `/api/ps`; no llamarla pico de RAM ni consumo exclusivo de VRAM del sistema.
- Contar documento/página y **cita textual completa dentro del fragmento**, top-1/top-3/top-5 y MRR. Esto es un criterio automático acotado, no evaluación semántica humana de suficiencia. Separar latencia de embedding, búsqueda y suma; registrar errores sin sustituirlos por ceros. Los controles pueden recuperar candidatos: no equivalen a fallos de abstención de un generador que aquí no se ejecuta.

## Fuentes primarias

Consultadas para este protocolo el 2026-11-23. Los tamaños son los publicados, no mediciones de memoria. Se conservarán digests y licencias reales después de descargar.

- [Qwen3 Embedding, ficha de los autores](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B): uso de instrucciones y licencia Apache-2.0.
- [Registro Qwen en Ollama](https://registry.ollama.com/library/qwen3-embedding/tags): variante `0.6b-q8_0` y tamaño.
- [BGE-M3, ficha de BAAI](https://huggingface.co/BAAI/bge-m3): multilingüismo, dimensión, licencia MIT y consultas sin instrucción.
- [Registro BGE-M3 en Ollama](https://ollama.com/library/bge-m3/tags): variante explícita `567m-fp16`.
- [API embed de Ollama](https://docs.ollama.com/api/embed): control de truncamiento y tiempos.
- [SQLite FTS5](https://sqlite.org/fts5.html): búsqueda BM25 y tokenizador Unicode.

## Decisión experimental

Se mantienen SQLite y el modelo operativo sin cambios. Los dos modelos son candidatos del ensayo, no una elección de producción. Se prefiere conservar el actual salvo una mejora respaldada que compense recursos y complejidad. La muestra pequeña puede producir empates y no permite declarar un ganador general.

## Ejecución posterior

El [informe del piloto](../../evaluation/reports/embedding-pilot-2026-11-23.md) registra digests, configuración, resultados y límites de las tres pasadas por modelo. Ambos usaron el mismo hash de 36 fragmentos. La recomendación provisional conserva Qwen3 de referencia y requiere medir el catálogo del producto antes de cualquier cambio operativo. La ejecución local no cierra #20/#21 ni M3.
