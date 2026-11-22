# Conversación con evidencia documental

## Evaluación de la línea base

Se comparó `0e7861a` con el incremento conversacional en un Intel Core i5-1334U. Se usó el mismo catálogo SQLite con 183 PDF activos y 3,796 fragmentos, Qwen3 Embedding 0.6B Q8_0 y Phi-4 Mini Q4_K_M en Ollama local. Se mantuvo el límite de 60 segundos por consulta. Cada escenario abrió su propia sesión HTTP. Las citas y el texto hacen parte de lo evaluado.

La implementación anterior logró **5 de 12** turnos esperados. Un saludo recuperó una convocatoria de 2022 porque incluía «¡Hola!». El seguimiento «¿Y cuándo cierra?» descartó el tema de admisión usado en la pregunta anterior. Para preguntas con fechas, precio o correo, en ocasiones la página era pertinente pero el selector omitía el hecho pedido.

## Resultados

El incremento logró **12 de 12** turnos esperados. Estos tiempos corresponden a una pasada de la API en el equipo de desarrollo. Incluyen recuperación y respuesta. El navegador, el dictado y la síntesis de voz quedan fuera de la medición.

| Turno | Línea base | Validación final |
|---|---|---|
| Saludo | 32.08 s y cita irrelevante | Orientación en 1.1 ms |
| ¿Cuándo abre el registro de admisión 2026? | Abstención | 16 de febrero, 388.7 ms |
| ¿Y cuándo cierra? | Abstención | 29 de mayo de 2026 con cita al PDF, 265.5 ms |
| ¿Dónde me registro y cuándo cierra? | 57.42 s y fecha ausente | Página Aspirantes y fecha de convocatoria, 334.6 ms |
| Importe del examen de admisión | 40.72 s y monto ausente | $750.00, página 2, 641.5 ms |
| Tipo de correo para registrarse | 19.10 s y frase sobre otro requisito | Correo electrónico personal, página 2, 406.6 ms |
| Duración de SOLIDWORKS | 40 horas, 918.1 ms | 40 horas, página 1, 371.0 ms |

Los controles confirmaron que una sesión sin tema pide aclaración, una consulta por 2099 se abstiene y la petición de calificaciones privadas recibe orientación de alcance. Las pruebas de integración cubrieron además el reinicio, la retirada de una versión, los resultados parciales, dos montos diferentes en el mismo año y la selección de una frase sin el valor pedido.

En una iteración con contexto reducido, la consulta sobre correo llegó a 60 s. La versión final lee ese requisito del propio pasaje cuando el tipo de correo y el registro aparecen juntos. Esta salida se validó sobre los PDF ya indexados y conserva la cita de página. [Arquitectura](../../docs/architecture/unified-knowledge-workflow.md) · [Investigación y decisión](../../docs/decisions/0013-conversational-evidence.md)

La comparación de recuperación con los [35 casos previos](../datasets/pdf-rag/cases.jsonl) mantuvo la página y el hash esperados en **30 de 30** preguntas positivas, tanto antes como después. Tres de cinco controles produjeron candidatos en ambas versiones. Esa medición termina en los pasajes recuperados y sirve para detectar regresiones antes de evaluar el texto final. La mediana de recuperación para la reserva pasó de 446 a 867 ms en esa corrida.

En una pregunta abierta sobre cómo acredita su estancia legal un aspirante extranjero de 2026, Phi-4 Mini seleccionó el requisito de la convocatoria y citó la página 2. Separar los bloques extraídos permitió responder con el pasaje pertinente y evitar arrastrar el monto de un trámite anterior. La llamada final tardó **52.65 s**. Los doce turnos de la tabla comprueban orientación, seguimiento y rutas con datos explícitos. La latencia del lector sigue siendo un límite para las preguntas abiertas. [Convocatoria de ingreso 2026, página 2](https://www.upvictoria.edu.mx/wp-content/uploads/2026/02/CONVOCATORIA-PARA-NUEVO-INGRESO-SEPTIEMBRE-2026.pdf#page=2)

## Reproducción

```bash
uv run --locked --offline python -m evaluation.run_kiosk_conversation --root runtime/rag-operational --output runtime/rag-operational/conversation-evaluation.json
```

El evaluador lee [preguntas predefinidas](../datasets/pdf-rag/kiosk-conversations.json), comprueba estado, hechos y URLs admitidas, y devuelve error si algún turno se desvía. Es una comprobación acotada de extremo a extremo con datos públicos. El registro de evaluación contiene esos turnos de prueba. Las conversaciones ordinarias conservan su contexto temporal de sesión.

Pasaron 69 pruebas unitarias con una omitida y 25 pruebas de integración. Pasaron la validación estructural de M1 y los recorridos en Brave del kiosco y la administración con servicios simulados. La prueba sobre el equipo de instalación sigue pendiente.

## Próximas verificaciones

- Ampliar la reserva con preguntas abiertas, referencias ambiguas y consultas de voz en español. Medir el porcentaje de afirmaciones respaldadas además de la presencia de la página y la latencia.
- Verificar la vigencia de las convocatorias y distinguir en catálogo la entidad publicadora del sitio que aloja el archivo. Una evidencia histórica conserva su valor para preguntas de ese ciclo.
- Medir en el equipo de instalación el selector de frases y la voz. Comparar un lector local más pequeño con la versión actual bajo los mismos casos y citas.
