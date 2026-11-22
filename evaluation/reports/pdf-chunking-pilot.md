# Informe final del piloto de fragmentación de PDF

**21 de noviembre de 2026 · Desarrollo local · Base Git `0fcfd4b`**

El corte fijo y el estructural recuperaron evidencia completa en **9 de 10 casos** cada uno. El estructural entregó **39 % menos caracteres** en las preguntas respondibles, pero perdió un caso que el fijo resolvió. Conforme al criterio del piloto, se mantiene **A como referencia**. El resultado justifica investigar los dos desacuerdos antes de elegir el corte para una colección más amplia.

## Alcance y criterio

Se compararon ventanas fijas de 1 000 caracteres (A) y agrupaciones por estructura con el mismo máximo (B), sobre una entrada común. Cada consulta recibió hasta dos pasajes y 2 000 caracteres. La implementación reutiliza el tokenizador y el ranking BM25 del kiosco (`k1=1.2`, `b=0.75`). El corpus experimental reúne los tres PDF y el texto de búsqueda incluye el mismo título y periodo para las dos variantes. Las preguntas y referencias proceden del [plan del piloto](../../docs/research/pdf-chunking-pilot-plan.md).

El criterio de avance fue el del plan. Recomendar una segunda muestra para B si mejora el número de casos completos sin añadir errores críticos ni perder trazabilidad. La calificación cuenta 2 si los pasajes permiten recuperar todos los hechos y localizarlos, 1 si la evidencia es parcial y 0 si falta o relaciona incorrectamente los hechos. El control N1 se interpreta por separado como recuperación de distractores.

La verificación de originales y la calificación son revisiones técnicas asistidas. La aceptación humana y la vigencia institucional requieren su propio registro.

## Ejecución y evidencia

| Tarea | Resultado |
|---|---|
| P01 · Fijar fuentes | Tres SHA-256 coincidentes con el manifiesto, seis páginas de convocatoria, cuatro de Eclass y una del mapa curricular. |
| P02 · Verificar extracción | Se cotejaron visualmente las 11 páginas y los pasajes de referencia. Una extracción con Poppler 26.10.0 normalizó espacios, retiró encabezados corridos y pies repetidos, y reconstruyó ocho filas del calendario y 56 celdas de materia y horas del mapa por cuatrimestre. |
| P03 · Congelar referencias | Diez respuestas del plan verificadas contra los PDF. Se reconoció la prosa de la página 4 de la convocatoria como apoyo alternativo en C2 cuando conserva las asociaciones. Se incluyó N1 como control sin respuesta. |
| P04 · Preparar A y B | Dos inventarios con cobertura contigua de la misma secuencia por PDF, límites de 1 000 caracteres, IDs estables y asociación con página y apartado mediante posiciones. |
| P05 · Ejecutar | Once consultas por variante. Se conservaron texto, orden, procedencia, longitud y tiempos de las dos ejecuciones. |
| P06 · Calificar | Un subagente evaluó los pares con etiquetas neutrales y orden alternado. Se ocultaron IDs de fragmento y la clave de correspondencia. Los cortes podían dar pistas. La calificación se registró antes de cruzarla con la clave. |
| P07 · Reproducir y recomendar | Dos ejecuciones sobre la entrada congelada produjeron resultados idénticos byte por byte, con tiempos guardados aparte. La recomendación sigue la regla del plan. |

| Fuente | ID en el manifiesto | SHA-256 |
|---|---|---|
| Convocatoria | `upv-pdf-45347-3d36c0f5e861` | `3d36c0f5e8619e2de93795a1a9a983fce81a4b47a60afcaf9e781499f0657984` |
| Lineamientos de Eclass | `upv-pdf-29584-4ce8d36a3a96` | `4ce8d36a3a966d62580edbc99168c24f21dc1baf50d1b65ed3e5c68b19dd7082` |
| Mapa curricular | `upv-pdf-40798-31abafcd04f3` | `31abafcd04f3aa529047339a100052f51e9e382d7f18c5ce54a305b78f190e0b` |

## Resultados por pregunta

| Caso | A | B | Evidencia o fallo observado |
|---|---:|---:|---|
| C1 | 2 | 2 | Plazo de solicitud y acceso por SIISU aspirantes. Convocatoria p. 2. |
| C2 | 2 | 1 | A recuperó ambas filas del calendario, p. 6. B obtuvo el rango de inglés en prosa y omitió el de admisión. |
| C3 | 2 | 2 | Asociación entre Ingeniería Mecatrónica y TSU en Automatización. Convocatoria p. 1. |
| C4 | 2 | 2 | Fecha y lugar de la inducción por definir. Calendario p. 6. |
| E1 | 2 | 2 | Botón Google y uso del correo institucional según la guía docente. Eclass p. 1. |
| E2 | 1 | 2 | A recuperó los videotutoriales, pero cortó la frase que identifica al segundo público. B conservó la recomendación completa. Eclass p. 2. |
| E3 | 2 | 2 | Ojo abierto en la fila de autoinscripción de estudiantes. Eclass p. 4. |
| M1 | 2 | 2 | Carrera y fecha inicial rotulada en el mapa. Mapa p. 1. |
| M2 | 2 | 2 | Inglés V en quinto e Inglés VI en séptimo. Mapa p. 1. |
| M3 | 2 | 2 | Diseño Asistido por Computadora en octavo, distinto de Ingeniería Asistida por Computadora en noveno. Mapa p. 1. |
| **Completos** | **9/10** | **9/10** | Ocho casos completos en ambos métodos, uno exclusivo de cada método. |

| Métrica | A · Fijo | B · Estructural |
|---|---:|---:|
| Completos en convocatoria / Eclass / mapa | 4/4 · 2/3 · 3/3 | 3/4 · 3/3 · 3/3 |
| Parciales | 1 | 1 |
| Errores críticos de asociación observados | 0 | 0 |
| Errores de página en citas relevantes observados | 0 | 0 |
| Fragmentos indexados | 23 | 54 |
| Caracteres devueltos en los diez casos respondibles | 18 604 | 11 349 |
| Referencias fragmento–página en esos diez casos | 28 | 23 |
| Preparación de fragmentos e índice en primera ejecución | 2,93 ms | 3,41 ms |
| Mediana de búsqueda en los diez casos, primera ejecución | 0,040 ms | 0,077 ms |

Las referencias fragmento–página cuentan cada página citada por cada fragmento devuelto, con repeticiones. Los tiempos corresponden a una corrida en Linux x86-64 con Intel Core i5-1334U y Python 3.14.9. Excluyen Poppler y el modelo de respuesta. Su escala y el tamaño del corpus limitan la comparación de rendimiento.

**Control N1.** Ambas variantes devolvieron dos pasajes de la convocatoria de 2026. Ninguno aporta una fecha de examen para ingreso de 2027. La prueba midió los distractores que llegan a una eventual etapa de respuesta. La abstención del asistente requiere medir esa etapa.

## Qué explica el empate

- **C2 es un fallo de ranking de B.** El fragmento del calendario con las dos asociaciones exactas existe y ocupó el tercer puesto. Como diagnóstico se amplió la inspección del ranking, manteniendo los dos primeros como presupuesto oficial.
- **E2 combina un corte de A con un fallo de ranking.** El primer resultado termina antes de nombrar a profesores de nuevo ingreso. El fragmento vecino comienza con ese dato y quedó sexto. El segundo resultado pertenecía a la convocatoria. B mantuvo juntas las dos partes del consejo.
- Ambos métodos se beneficiaron de la misma reconstrucción de columnas. Que ambos acierten las tres preguntas del mapa verifica esa entrada común para esos casos. Los adaptadores dependen del diseño de las tres copias. Las anotaciones y totales del mapa se conservaron en bloques generales y quedan fuera de los casos calificados. La celda combinada de inducción conserva la leyenda completa de fecha y lugar.

El siguiente ensayo debe distinguir dos hipótesis. La recuperación por apartados puede reducir texto sin sacrificar cobertura, y dar peso al encabezado de un calendario puede ayudar a rankear correctamente las consultas de varias fases. Conviene probarlas con documentos y preguntas nuevos, conservando A y estos resultados como referencia.

## Reproducción

Desde la raíz, con el manifiesto, las tres copias y Poppler. Los archivos generados se guardan en `runtime/chunking-pilot/`.

```bash
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m evaluation.prepare_pdf_chunking_pilot
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m evaluation.pdf_chunking_pilot --input runtime/chunking-pilot/input.json --output-dir runtime/chunking-pilot/run-1
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m evaluation.pdf_chunking_pilot --input runtime/chunking-pilot/input.json --output-dir runtime/chunking-pilot/run-2
cmp runtime/chunking-pilot/run-1/results.json runtime/chunking-pilot/run-2/results.json
```

- SHA-256 de `input.json`: `5576ecc7acded6b7dd61439153fe9f6ab22997fa3a10906259fdf55b238c4042`.
- SHA-256 de `results.json` por corrida: `d231740cab8ceb9ace1391cad1aafdc513465b0bdf1f46698364c58ca5153a22`.
- Evidencia local de calificación: `scoring-packet.md`, `scoring-key.json` y `blind-scores.json`.
- La suite unitaria registró 55 pruebas, con 54 aprobadas y una omitida. La comparación léxica existente también se ejecutó correctamente.
