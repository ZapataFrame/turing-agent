# 0013 — Recuperación documental para una conversación de kiosco

**Fecha** 2026-11-22. **Alcance** Incremento local sobre SQLite, los PDF existentes y Ollama. La aceptación en el equipo del kiosco requiere pruebas aparte.

## Problema

La línea base `0e7861a` busca con BM25 y embeddings fusionados por RRF. Envía unos pocos fragmentos a Phi-4 Mini, que selecciona frases numeradas. Ya se pueden verificar las citas del catálogo y hay referencias web de consulta rápida. Al recibir «¿Y cuánto cuesta?», el historial solo llega a la selección final y se recupera con una pregunta sin tema. Tampoco se busca el fragmento contiguo cuando una tabla o sección se corta. Un número de fragmento válido por sí solo permite devolver un requisito en respuesta a una pregunta de fechas.

## Alternativas

| Arquitectura | Aplicación al kiosco | Costo y verificación |
|---|---|---|
| Recuperación híbrida con contexto de sesión y ventana local | Resuelve seguimientos reconocibles con el último tema respaldado y recupera fragmentos contiguos de la versión publicada. | Usa el catálogo existente, con lecturas acotadas y control de vigencia. Se puede medir qué página se recupera y cuál se cita. |
| Reescritura con LLM y recuperación jerárquica | Puede resolver referencias menos explícitas y preguntas de síntesis sobre un documento largo. | Añade una inferencia de reescritura y potencialmente otro índice. La latencia y la fidelidad de la reescritura en español requieren comparación. |
| Agente iterativo con recuperación y crítica | Puede buscar evidencia varias veces ante preguntas complejas. | Aumenta el número de inferencias y dificulta fijar tiempos, evaluar el efecto de cada búsqueda y delimitar el acceso a datos. |

QReCC estudia la reescritura de seguimientos y evalúa recuperación y lectura por separado. Haystack documenta la recuperación por ventana y la reunión jerárquica. RAPTOR indexa resúmenes a varios niveles, mientras Self-RAG entrena un modelo para recuperar y criticar. Para los PDF ya indexados, se adopta una ventana de fragmentos contiguos y reescritura acotada en español. Lost in the Middle motiva limitar el tamaño de la evidencia y ALCE motiva comprobar el respaldo de la cita además de su identificador. [QReCC](https://aclanthology.org/2021.naacl-main.44/) · [SentenceWindowRetriever](https://docs.haystack.deepset.ai/docs/3.3/sentencewindowretriever) · [RAPTOR](https://arxiv.org/abs/2401.18059) · [Self-RAG](https://arxiv.org/abs/2310.11511) · [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) · [ALCE](https://aclanthology.org/2023.emnlp-main.398/)

## Comportamiento y criterios de aceptación

1. Mantener contexto en memoria dentro de la sesión. Extender una pregunta elíptica con el tema público ya establecido y distinguir un año explícito de una solicitud vigente. Dar orientación al saludar y pedir un dato concreto si falta el referente.
2. Buscar en el catálogo original y anexar contextos vecinos relevantes de la misma versión y sección o página. Cada pasaje conserva localizador propio. Revalidar las fuentes si cambia la generación del catálogo.
3. Resolver dos preguntas claramente separables aprovechando páginas web y PDF. Si falta una parte, indicar qué queda por confirmar. Presentar listados de convocatorias distintas con su atribución.
4. Validar que las selecciones de fechas y magnitudes incluyan el tipo de dato solicitado. Usar controles para cita inexistente, texto irrelevante, cambios de sesión, retiro de fuentes y consultas privadas. Medir también la respuesta y la latencia con Ollama real.

El incremento reutiliza Python, SQLite, Ollama y los contratos actuales. La evaluación con datos del propio catálogo guía cualquier cambio futuro de modelo, de framework o de índice. Find Skills localizó `rag-eval` de NVIDIA. Su flujo está diseñado para NVIDIA RAG Blueprint y RAGAS, así que aquí se usa la API local para evaluar el producto. [Ficha de la skill](https://www.skills.sh/nvidia/skills/rag-eval)
