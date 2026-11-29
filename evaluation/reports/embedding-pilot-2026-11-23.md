# Comparación piloto de embeddings

Fecha local: 2026-11-23, America/Monterrey. Entrega local en `codex/pdf-selection-review`, sin commit, PR ni cambio del modelo operativo. Seguimiento: [M3-R2 #20](https://github.com/ZapataFrame/turing-agent/issues/20), [M3-06 #21](https://github.com/ZapataFrame/turing-agent/issues/21), [milestone M3](https://github.com/ZapataFrame/turing-agent/milestone/2). La revisión humana de M1 y la aceptación de M3 permanecen pendientes.

## Resultado y recomendación provisional

Mantener Qwen3 Embedding como referencia para el siguiente ensayo con el catálogo y fragmentación del producto. En esta muestra su recuperación híbrida encontró la cita de las doce preguntas positivas entre cinco candidatos; BGE-M3 encontró once. BGE-M3 acertó más veces la primera posición y su memoria residente reportada fue menor. La muestra no establece un ganador general ni justifica cambiar el índice operativo.

| Método | Cita en top-1 | Cita en top-3 | Cita en top-5 | MRR de cita hasta top-5 |
| --- | ---: | ---: | ---: | ---: |
| BM25 FTS5 | 7/12 | 10/12 | 11/12 | 0.7153 |
| Qwen3, vector denso | 5/12 | 8/12 | 12/12 | 0.6167 |
| Qwen3, híbrido | 7/12 | 11/12 | 12/12 | 0.7389 |
| BGE-M3, vector denso | 5/12 | 7/12 | 10/12 | 0.5486 |
| BGE-M3, híbrido | 8/12 | 10/12 | 11/12 | 0.7708 |

Son doce preguntas distintas repetidas tres veces, no 36 casos independientes. Los rankings híbridos fueron idénticos entre repeticiones. El fallo híbrido BGE-M3 es P08, tutoría en el Reglamento de Alumnos: la evidencia existe en página 2, pero no entra en sus cinco primeros resultados. Esto no demuestra que el documento sea inútil. Una página correcta sin la cita completa no cuenta como acierto de cita.

Los controles de biblioteca, calificaciones y ubicación interior recuperaron candidatos híbridos con ambos modelos; el de 2028 no recuperó candidatos debido al filtro de periodo. No se invocó generador ni política de abstención: esas coincidencias no son respuestas inventadas ni una evaluación de privacidad del backend.

## Equipo y tiempos observados

Intel Core i5-12450H, 8 núcleos/12 hilos, 31 GiB de RAM visibles, NVIDIA RTX 3050 Laptop de 4,096 MiB, controlador 615.78.08, CachyOS. Python 3.14.8; versiones de SQLite y Ollama en el [resumen JSON](embedding-pilot-2026-11-23.json). Los resultados describen este equipo, no la PC candidata Windows con RTX 4060 Ti.

| Medición | Qwen3 0.6B Q8_0 | BGE-M3 567M FP16 |
| --- | ---: | ---: |
| Primera consulta tras descargar el modelo de memoria | 22.39 s | 15.86 s |
| Vectorización de los 36 fragmentos, tras esa carga | 2.34 s | 10.16 s |
| Embedding por consulta: mediana de 48 observaciones calientes | 16.16 ms | 11.02 ms |
| Embedding por consulta: p95 de esas 48 observaciones | 20.48 ms | 1,793.59 ms |
| Máximo observado en las consultas calientes | 4,039.68 ms | 4,865.64 ms |
| Búsqueda combinada local: mediana | 0.382 ms | 0.420 ms |
| Embedding + búsqueda: mediana | 16.49 ms | 11.51 ms |
| Embedding + búsqueda: p95 | 21.56 ms | 1,793.99 ms |
| `size_vram` reportado por Ollama al final | 2,127,382,445 bytes | 664,000,265 bytes |

La primera pasada caliente tuvo picos: su p95 fue 4,039.68 ms con Qwen y 4,865.64 ms con BGE. En pasadas 2/3, el p95 de embedding bajó a 18.59/18.01 ms con Qwen y 13.14/11.90 ms con BGE. El p95 agregado puede ocultar el peor caso de una muestra pequeña. No se aisló la causa de los picos ni se limpió la caché del sistema o del motor; las consultas idénticas repetidas pueden beneficiarse de ella. No extrapolar estas medianas a preguntas nuevas o al arranque del kiosco. Un solo arranque por modelo no caracteriza su distribución en frío.

La búsqueda medida incluye las ramas léxica, vectorial y fusión del comparador. No mide cada rama por separado ni el almacenamiento completo del producto. Las lecturas de memoria son residencia estimada por `/api/ps`, no picos de GPU, RAM total ni uso conjunto con voz/avatar. Deben comprobarse con monitorización de hardware antes de elegir por memoria.

## Insumos y configuración

Se siguió el [protocolo preparado antes de medir](../../docs/research/m3-embedding-pilot.md): cuatro PDFs, 18 páginas Poppler, 36 ventanas de 180 palabras con solapamiento de 40, título y periodo como prefijo. Mismos 12 positivos y cuatro controles, top-5, filtro de año explícito, coseno exacto y RRF con constante 60. Los casos se comprobaron contra el texto completo del fragmento y la página/hash esperados.

Qwen recibe el prefijo de consulta de su receta; BGE recibe la consulta sin instrucciones. Todos los pasajes son iguales. Contexto solicitado 2,048, `truncate: false`, lotes de cuatro y tres pasadas calientes en orden fijo. Se descargó y ejecutó un modelo a la vez y se retiró de memoria al terminar.

| Modelo exacto | Digest | Descarga instalada |
| --- | --- | ---: |
| `qwen3-embedding:0.6b-q8_0` | `ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d` | 639,150,858 bytes |
| `bge-m3:567m-fp16` | `7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab` | 1,157,672,605 bytes |

Ambos devolvieron 1,024 dimensiones. Qwen declara Apache-2.0 en la ficha de sus autores, pero este paquete Ollama no devolvió aviso de licencia local. BGE declara MIT en la ficha y devuelve un aviso MIT con marcadores genéricos de autor/año. Se conservan estas diferencias sin inventar atribuciones; revisar los avisos antes de redistribuir paquetes. Las referencias primarias y condiciones están en el protocolo. No se cambió la licencia del proyecto.

Originales, fragmentos, vectores y resultados completos están en `runtime/`, fuera de Git. El resumen versionado conserva los hashes de resultados detallados y del JSON común. Cada modelo tiene su archivo de vectores; no se mezclaron con el catálogo del kiosco.

## Reproducción y comprobaciones

Sin dependencias Python nuevas; requiere SQLite con FTS5 y Ollama preparado en loopback. Descargas ejecutadas:

```bash
ollama pull qwen3-embedding:0.6b-q8_0
ollama pull bge-m3:567m-fp16
```

Con la instantánea del piloto disponible, se ejecutaron:

```bash
python -m evaluation.compare_pilot_embeddings prepare --snapshot runtime/pdf-selection/frozen --output runtime/embedding-pilot/common.json
python -m evaluation.compare_pilot_embeddings run --input runtime/embedding-pilot/common.json --output runtime/embedding-pilot/qwen3.json --model qwen3-embedding:0.6b-q8_0 --repetitions 3
python -m evaluation.compare_pilot_embeddings run --input runtime/embedding-pilot/common.json --output runtime/embedding-pilot/bge-m3.json --model bge-m3:567m-fp16 --repetitions 3
python -m unittest tests.unit.test_embedding_pilot tests.unit.test_pdf_pilot tests.unit.test_public_pdf_collection
```

El preparador y las salidas rechazan destinos ya existentes; usar otra carpeta para una nueva corrida. Pasaron 16 pruebas focalizadas. Se comprobó coincidencia del hash de fragmentos común en ambos resultados, hashes de vectores por modelo y estabilidad de los rankings. No se ejecutó la suite del producto, API, navegador, Docling, STT/TTS o LivLiv, ya que el ensayo está aislado y no modifica esos componentes.

## Alcance de la conclusión

La cita textual es un indicador automático acotado, no aceptación semántica humana. El piloto no contiene una reserva independiente y las preguntas nombran periodos que simplifican la búsqueda. Se requiere ampliar con paráfrasis, periodos ambiguos y casos reservados, evaluar la extracción Docling del producto y medir con el catálogo completo y motores conjuntos antes de cambiar el modelo operativo. Las issues #20/#21 siguen abiertas.
