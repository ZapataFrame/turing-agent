# M2-03/04/07 — Investigación de Ollama, ensayo controlado y adaptador aislado

Fecha: 2026-11-20. Estado: **investigado**, **adaptador implementado y probado de forma aislada**, y **ensayo controlado preliminar ejecutado en CPU (Linux)**; decisión definitiva de modelo (`M2-05`), validación en el equipo candidato con GPU/Windows 11 Pro y ejecución conjunta con RAG/voz/avatar siguen **pendientes**.

## 1. Problema, entradas, salidas y papel en el kiosco

En la arquitectura propuesta del kiosco UPV, Ollama ejecuta la inferencia local del modelo de lenguaje (LLM) detrás del backend:

```text
Backend (prompt de sistema + evidencia recuperada + historial efímero + esquema JSON)
  → POST http://127.0.0.1:11434/api/chat (loopback exclusivo, sin proxy ni redirects)
  → Ollama local (decodificación restringida al esquema JSON)
  → Backend valida estructura, citas, acciones y vigencia de sesión
```

- **Entradas:** lista acotada de mensajes (`system`, `user`, `assistant`) y un `output_schema` en formato JSON Schema (tipo `object`). El texto del visitante y los fragmentos del corpus entran como datos, nunca como instrucciones con privilegio de sistema.
- **Salidas:** objeto JSON estructurado que el backend validará antes de presentar texto, citas o acciones. Ollama no sustituye la recuperación RAG, la validación de citas, el control de sesiones ni STT/TTS.
- **Conceptos clave para el kiosco:**
  - **Tokens y ventana de contexto (`num_ctx`):** el texto se fragmenta en tokens. Una ventana mayor permite más evidencia e historial, pero aumenta la memoria de la caché KV (KV-cache) y el tiempo de evaluación del prompt (`prompt_eval_duration`).
  - **Cuantización (p. ej. `Q4_K_M`):** reduce el tamaño de los pesos de ~16 bits a ~4 bits efectivos por parámetro para que modelos de 3.8B–8B quepan en 8 GB de VRAM junto con la caché KV, a costa de una ligera pérdida de precisión.
  - **RAM frente a VRAM y transferencia a CPU (offload):** si el modelo + KV-cache exceden la VRAM disponible (8 GB en la RTX 4060 Ti candidata), Ollama reparte capas a RAM/CPU, incrementando notablemente la latencia. En el equipo actual de desarrollo (sin GPU dedicada NVIDIA), el 100 % del modelo se ejecuta en CPU/RAM.
  - **Streaming frente a salida estructurada sin streaming:** en `M2-07` se implementa `POST /api/chat` con `stream: false` y `format: output_schema` para validar la respuesta completa y sus referencias antes de entregarla, evitando publicar fragmentos sin validar.

## 2. Alternativas de integración y configuración

Ollama está confirmado por decisión previa (`M0-01`), por lo que la evaluación compara **modos de integración** y **configuraciones de modelo local**:

| Dimensión | Opción A | Opción B | Elección en M2-07 |
| --- | --- | --- | --- |
| Cliente HTTP | `aiohttp` directo sobre `/api/chat` y `/api/tags` | SDK `ollama` Python | **`aiohttp` directo:** evita una dependencia adicional de alto nivel, permite exigir `trust_env=False`, `proxy=None`, `allow_redirects=False`, validación estricta de loopback, lectura acotada de bytes y propagación directa de `asyncio.CancelledError`. |
| Modo de salida | `format: <JSON Schema>` con `stream: false` | `format: "json"` o texto libre | **`format: <JSON Schema>` + `stream: false`:** fuerza decodificación estructurada en el servidor y permite validar campos obligatorios en el adaptador antes de pasar a M4. |
| Exposición | Solo loopback (`127.0.0.1`, `localhost`, `::1`) | Host configurable abierto | **Loopback exclusivo:** cumple la regla de mantener inferencia fuera de acceso público directo. |

## 3. Instalación local observada, fuentes primarias y licencias

### 3.1 Entorno de pruebas observado (distinto del equipo definitivo)

- **Sistema:** Linux x86_64, CPU AMD Ryzen 7 7730U (16 hilos), 14 GiB RAM, sin GPU NVIDIA (`nvidia-smi` no disponible).
- **Diferencia con el equipo candidato (`M0-04`):** el equipo candidato contempla Ryzen 7 5800X, 32 GB RAM, RTX 4060 Ti 8 GB VRAM y Windows 11 Pro. Las mediciones de este documento **no se extrapolan** al equipo definitivo ni acreditan rendimiento con GPU/voz/avatar.
- **Runtime observado:** Ollama `0.34.4` en `http://127.0.0.1:11434`, Python `3.14.10` (fijado `>=3.14,<3.15` en `pyproject.toml`), `aiohttp==3.14.5`.
- **Almacenamiento local de modelos:** `/usr/share/ollama/.ollama/models/blobs/` (fuera del repositorio Git; no se descargaron modelos nuevos ni se alteró la configuración instalada).

### 3.2 Inventario de modelos ya presentes en Ollama local (`ollama list` / `/api/tags`)

| Modelo | Digest exacto (SHA-256) | Parámetros / Cuantización | Contexto máx. | Tamaño en disco | Licencia | Rol en M2 |
| --- | --- | --- | --- | --- | --- | --- |
| `phi4-mini:latest` | `78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753` | 3.8B / `Q4_K_M` (GGUF, `phi3`) | 131 072 | 2.49 GB | **MIT License** (Microsoft) | **Candidato A medido** |
| `llama3.1:latest` | `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` | 8.0B / `Q4_K_M` (GGUF, `llama`) | 131 072 | 4.92 GB | **Llama 3.1 Community License Agreement** (Meta) | **Candidato B medido** |
| `qwen2.5-coder:7b` | `dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364` | 7.6B / `Q4_K_M` (GGUF, `qwen2`) | 32 768 | 4.68 GB | **Apache License 2.0** (Alibaba Cloud) | Presente localmente; especializado en código, no seleccionado para el ensayo conversacional en español. |

### 3.3 Fuentes primarias consultadas (2026-11-20)

- **Ollama (runtime y API REST):** licencia MIT en [github.com/ollama/ollama/blob/main/LICENSE](https://github.com/ollama/ollama/blob/main/LICENSE); documentación de API `/api/chat` y salidas estructuradas (`format`) en [github.com/ollama/ollama/blob/main/docs/api.md](https://github.com/ollama/ollama/blob/main/docs/api.md) y [docs.ollama.com/faq](https://docs.ollama.com/faq).
- **Phi-4-mini (Microsoft):** pesos bajo licencia MIT (`microsoft/Phi-4-mini-instruct` en Hugging Face y manifiesto verificado localmente mediante `ollama show phi4-mini:latest --license`). Permite uso académico y comercial conservando el aviso de copyright y licencia.
- **Llama 3.1 (Meta):** pesos bajo *Llama 3.1 Community License Agreement* (23 de julio de 2024, verificado mediante `ollama show llama3.1:latest`). Permite uso académico/comercial sin regalías por debajo de 700 millones de MAU, exige conservar atribución/licencia, cumplir la *Acceptable Use Policy* y prefijar con «Llama» cualquier modelo derivado distribuido; no es una licencia OSI estricta.
- **Qwen2.5-Coder-7B-Instruct (Alibaba Cloud):** pesos bajo licencia Apache 2.0 (`Qwen/Qwen2.5-Coder-7B-Instruct`, verificado mediante `ollama show qwen2.5-coder:7b`).

> **Nota sobre licencias:** las licencias de Ollama (MIT), de los pesos de cada modelo y de las dependencias Python (`aiohttp`, Apache 2.0) son independientes de la licencia pendiente del código del repositorio y de las licencias futuras de LivLiv/personajes/voces.

## 4. Matriz comparativa de configuraciones candidatas

| Criterio | `phi4-mini:latest` (3.8B `Q4_K_M`) | `llama3.1:latest` (8.0B `Q4_K_M`) |
| --- | --- | --- |
| Licencia de pesos | MIT (permisiva, sin restricciones de uso por dominio) | Llama 3.1 Community License (atribución, AUP, límite 700M MAU) |
| Memoria observada (`num_ctx=4096`) | 3.1 GB (100 % CPU en host de pruebas) | 5.6 GB (100 % CPU en host de pruebas) |
| Margen estimado en GPU de 8 GB (teórico, **medición pendiente**) | Alto (~4.9 GB libres para KV/STT/TTS) | Ajustado (~2.4 GB libres; riesgo de offload con STT/TTS) |
| Cumplimiento de JSON Schema (ensayo) | 5/5 (100 %) | 5/5 (100 %) |
| Fidelidad de citas (ensayo, 4 casos) | 3/4 estados exactos; 0 citas inventadas | 3/4 estados exactos; **1 cita inventada** en `no_evidence` |
| Redacción en español (ensayo) | Oraciones completas y naturales en español | Respuestas muy lacónicas en los casos `answered` |
| Operación local sin red | Sí (modelo ya almacenado localmente) | Sí (modelo ya almacenado localmente) |
| Validación en Windows 11 Pro + RTX 4060 Ti | Pendiente | Pendiente |

## 5. Ensayo controlado con evidencia pública fija (`M2-04`)

### 5.1 Protocolo reproducible

- **Insumos no de producción:** 4 casos de `evaluation/datasets/public/development.jsonl` (`dev-eclass-contact`, `dev-campus-address`, `dev-no-current-dates`, `dev-ambiguous-platform`) y sus documentos asociados en `evaluation/datasets/public/documents/` (en estado `review_pending`, usados solo como evidencia fija de ensayo técnico; **no se tocó** `reserved.jsonl`).
- **Configuración idéntica para ambos modelos:** `stream: false`, `format: <JSON Schema estricto>` (`status`, `text`, `cited_document_ids`, `additionalProperties: false`), `options: {"temperature": 0, "num_ctx": 4096}`.
- **Secuencia por modelo:** descarga previa de memoria (`keep_alive: 0`), comprobación `Ollama.health()`, ejecución en frío de la corrida 1 (`dev-eclass-contact`), corridas 2–4 en caliente, repetición en caliente de `dev-eclass-contact` (corrida 5), registro de `ollama ps`, comprobación directa con `Ollama.chat()` y descarga posterior (`keep_alive: 0`).

### 5.2 Resultados medidos (2026-11-20, 100 % CPU en Ryzen 7 7730U)

#### Configuración A: `phi4-mini:latest` (3.1 GB en `ollama ps`, `100% CPU`, `CONTEXT=4096`)

| Corrida | Caso | Arranque | Estado esperado / obtenido | Citas devueltas | Carga (ms) | Prompt (ms / tok) | Generación (ms / tok) | Total pared (s) |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | `dev-eclass-contact` | Frío | `answered` / `answered` | `["upv-eclass-public-home"]` | 3809.8 | 10405.0 / 327 | 7350.3 / 53 | 21.57 |
| 2 | `dev-campus-address` | Caliente | `answered` / `answered` | `["sic-upv-location-contact"]` | 1.1 | 3315.2 / 374 | 11451.0 / 83 | 14.79 |
| 3 | `dev-no-current-dates` | Caliente | `no_evidence` / `no_evidence` | `[]` | 1.1 | 3138.7 / 356 | 6453.2 / 47 | 9.64 |
| 4 | `dev-ambiguous-platform` | Caliente | `needs_clarification` / `no_evidence` | `[]` | 1.1 | 339.1 / 164 | 5241.6 / 39 | 5.61 |
| 5 | `dev-eclass-contact` | Caliente | `answered` / `answered` | `["upv-eclass-public-home"]` | 1.5 | 2662.7 / 327 | 7301.2 / 53 | 9.97 |

#### Configuración B: `llama3.1:latest` (5.6 GB en `ollama ps`, `100% CPU`, `CONTEXT=4096`)

| Corrida | Caso | Arranque | Estado esperado / obtenido | Citas devueltas | Carga (ms) | Prompt (ms / tok) | Generación (ms / tok) | Total pared (s) |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | `dev-eclass-contact` | Frío | `answered` / `answered` | `["upv-eclass-public-home"]` | 7332.6 | 24193.0 / 393 | 8477.5 / 35 | 40.01 |
| 2 | `dev-campus-address` | Caliente | `answered` / `answered` | `["sic-upv-location-contact"]` | 1.9 | 7618.8 / 445 | 19802.2 / 78 | 27.44 |
| 3 | `dev-no-current-dates` | Caliente | `no_evidence` / `no_evidence` | `["upv-admission-process-2026"]` (**no presente en la evidencia**) | 1.3 | 6744.5 / 421 | 14734.6 / 57 | 21.54 |
| 4 | `dev-ambiguous-platform` | Caliente | `needs_clarification` / `no_evidence` | `[]` | 1.1 | 770.4 / 192 | 8335.9 / 34 | 9.14 |
| 5 | `dev-eclass-contact` | Caliente | `answered` / `answered` | `["upv-eclass-public-home"]` | 1.2 | 6100.8 / 393 | 8638.1 / 35 | 14.74 |

### 5.3 Hallazgos cualitativos y límites del ensayo

1. **La decodificación estructurada garantiza forma, no fidelidad referencial:** en `dev-no-current-dates`, `llama3.1:latest` produjo un JSON válido con `status="no_evidence"`, pero incluyó una cita inexistente en el contexto (`upv-admission-process-2026` cuando solo se entregó `tamaulipas-upv-admission-2025`). Esto confirma la necesidad de validar en M4 que toda cita pertenezca a los fragmentos recuperados y que `no_evidence` no admita citas.
2. **Matices de vigencia y aclaración:** ambos modelos omitieron mencionar explícitamente las notas de vigencia (p. ej. que Eclass no declara fecha de actualización o que la ficha del SIC fue modificada en 2025) y clasificaron la pregunta ambigua `¿Cómo ingreso?` como `no_evidence` en lugar de `needs_clarification` (sin inventar pasos ni pedir contraseñas). El ajuste de prompts y validación semántica corresponde a M4.
3. **Diferencia frío frente a caliente y velocidad en CPU:** en CPU, `phi4-mini:latest` generó ~7.2–7.3 tok/s (9.97 s en caliente frente a 21.57 s en frío) y `llama3.1:latest` ~4.0–4.1 tok/s (14.74 s en caliente frente a 40.01 s en frío). El primer token en modalidad sin streaming coincide con la entrega del cuerpo completo; no se midió TTFT en streaming.
4. **Límites explícitos:** solo 4 casos de desarrollo (sin `reserved.jsonl`), 1 repetición caliente adicional, sin carga concurrente de STT/TTS/avatar y sin GPU dedicada.

## 6. Adaptador implementado (`M2-07`)

Implementado en [`apps/backend/ollama.py`](../../apps/backend/ollama.py) y verificado de forma aislada con servidor HTTP local en [`tests/unit/test_ollama.py`](../../tests/unit/test_ollama.py):

- **Interfaz pública:**
  - `Ollama(client: aiohttp.ClientSession, base_url: str, model: str, timeout: float)`
  - `async def chat(self, messages: list[dict], output_schema: dict) -> dict`
  - `async def health(self) -> bool`
  - Excepciones: `OllamaError`, `OllamaUnavailable`, `OllamaTimeout`, `OllamaInvalidOutput`.
- **Controles de seguridad y resiliencia:**
  - **Loopback exclusivo sin proxy:** rechaza cualquier `base_url` que no sea `http`/`https` sobre `localhost`, `127.0.0.0/8` o `::1`, así como credenciales embebidas, rutas, query/fragment o sesiones `aiohttp.ClientSession(trust_env=True)`. Todas las peticiones fijan `proxy=None` y `allow_redirects=False` (cualquier 3xx se rechaza como `OllamaUnavailable`).
  - **Sin persistencia ni fuga de contenido:** no escribe archivos ni registros de conversación; los mensajes de error nunca interpolan texto del visitante ni salida cruda del modelo.
  - **Límites razonables:** valida `timeout` finito en `(0, 300]` s, nombre de modelo, máximo de 64 mensajes, 32 768 caracteres por mensaje, 131 072 totales, 64 KiB para `output_schema`, y lectura acotada por bloques de hasta 1 MiB en `/api/chat` y 256 KiB en `/api/tags`.
  - **Cancelación cooperativa:** `asyncio.CancelledError` no se captura ni en `chat()` ni en `health()`, propagándose inmediatamente al llamador.
  - **Comprobación de salud:** `health()` consulta `GET /api/tags` y verifica que el modelo configurado (con o sin `:latest`) esté disponible; devuelve `False` ante caída, timeout, redirección o ausencia del modelo.

## 7. Recomendación provisional y siguientes pasos

- **Recomendación provisional para desarrollo inicial:** priorizar **`phi4-mini:latest`** como candidato base de partida en el siguiente paso de evaluación (`M2-05`) por su menor huella de memoria (3.1 GB frente a 5.6 GB), menor latencia en CPU (2.0× más rápido en frío y ~1.5× en caliente), licencia MIT sin restricciones adicionales y ausencia de citas inventadas en el ensayo.
- **Pendiente antes de cerrar M2-05:** repetir el ensayo en el hardware objetivo (Windows 11 Pro + RTX 4060 Ti de 8 GB), medir memoria compartida con STT/TTS/avatar y validar prompts refinados sobre todos los casos de desarrollo (manteniendo `reserved.jsonl` intacto hasta M9).
