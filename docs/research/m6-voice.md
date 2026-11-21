# M6 — Voz local: STT, TTS, captura y cancelación

Investigación inicial del 2026-11-20 para integrar entrada y salida de voz local opt-in en el kiosco UPV sin persistir audio de visitantes por defecto, sin llamadas externas y sin descargas al arrancar.

## Fundamentos y recorrido en el kiosco

El flujo de voz rodea al servicio RAG sin mezclarse con la recuperación ni con el adaptador del avatar:

```text
Micrófono (navegador, pulsar para hablar)
  → WAV PCM acotado en memoria (mono, 16 kHz, 16 bits)
  → Backend Voice.transcribe(wav) → STT local en loopback → texto revisable
  → Validación + RAG + Ollama → respuesta con citas
  → Backend Voice.synthesize(text) → TTS local en memoria → WAV PCM
  → Reproducción en navegador + sincronización posterior de avatar (M7)
```

- **Captura, frecuencia de muestreo y canales:** para voz humana basta audio PCM mono de 16 kHz y 16 bits (32 KB/s); limitar tamaño y duración en el backend acota RAM y latencia.
- **Detección de voz/silencio (VAD) frente a pulsar para hablar:** en un kiosco público con ruido ambiente, la escucha continua por VAD aumenta falsos disparos, captura conversaciones ajenas y puede realimentar la propia respuesta del altavoz (eco).
- **STT, normalización y TTS:** STT convierte audio en texto (una transcripción vacía por silencio no debe enviarse al RAG); TTS sintetiza texto validado en audio PCM.
- **Cancelación:** detener respuesta o cerrar sesión debe cancelar la petición HTTP al STT, terminar y esperar el subproceso TTS (`kill` + `wait`), y descartar audio tardío en la sesión siguiente.

## Alternativas evaluadas

### STT local

| Alternativa | Integración y recursos | Español, Windows 11 y licencia |
| --- | --- | --- |
| `whisper.cpp` (`whisper-server` HTTP loopback) | Proceso local separado en loopback (`POST /inference` con WAV en memoria, `GET /health`). Reutiliza `aiohttp.ClientSession(trust_env=False)` sin nuevas dependencias Python. Soporta CPU y GPU (CUDA/Vulkan). | Español sólido en modelos Whisper (`small`/`medium` cuantizados). Compilaciones nativas para Windows 11. Código MIT; pesos Whisper bajo licencia MIT. Medición conjunta con Ollama pendiente. |
| `faster-whisper` (CTranslate2 en Python) | Librería Python en proceso o servicio propio; requiere `ctranslate2`, `onnxruntime`/`tokenizers` y gestión de ruedas para CPython 3.14 y CUDA en Windows. | Español equivalente a Whisper. Código MIT; modelos Whisper MIT. Añade dependencias binarias al entorno del backend; pendiente de validar compatibilidad y VRAM conjunta en Windows 11. |

### TTS local

| Alternativa | Integración y recursos | Español, Windows 11 y licencia |
| --- | --- | --- |
| `eSpeak NG` (subproceso local `--stdin --stdout`) | Disponible en el entorno de desarrollo (`1.52.0`). Sin shell, texto por `stdin`, salida WAV en memoria por `stdout` (con ajuste de cabecera RIFF/data). Consumo de RAM mínimo (~decenas de MB) y 0 VRAM. | Incluye `es` y `es-419` (español latinoamericano/`es-mx`). Voz robótica de inteligibilidad funcional pero baja naturalidad. Windows 11 soportado. Licencia GPL-3.0 (invocado como subproceso independiente). |
| `Piper` (`piper1-gpl` / ONNX local) | Subproceso o librería local con modelos neuronales ligeros en CPU. Requiere descarga previa de voz `.onnx` + `.onnx.json` fuera de arranque. | Voces neuronales en español (`es_MX`, `es_ES`) mucho más naturales que eSpeak NG. Windows 11 soportado. Código GPL-3.0; cada voz conserva licencia y atribución propias (MIT/CC/etc.). Comparativa real pendiente al preparar voces locales. |

### Modo de captura

| Alternativa | Ruido, eco y privacidad | Accesibilidad y operación |
| --- | --- | --- |
| Pulsar para hablar (push-to-talk) | Evita escucha continua, minimiza activación accidental por ruido de pasillo y elimina la realimentación del propio altavoz si se deshabilita durante la reproducción. | Requiere botón visible y operable por teclado (además de texto siempre disponible). Recomendación inicial confirmada para el prototipo. |
| Escucha continua con VAD | Expuesto a ruido ambiente, conversaciones cercanas y eco; exige cancelación de eco acústico (AEC) y calibración en sitio. | Reduce una pulsación pero introduce riesgos de privacidad y disparos falsos. Descartado para la etapa inicial; reevaluar solo tras pruebas acústicas en M9. |

## Ensayo reproducible en el entorno de desarrollo

Fecha: 2026-11-20. Equipo de desarrollo Linux (Ryzen 7 7730U, sin GPU dedicada, `espeak-ng 1.52.0`, voz `es-419`, entrada por `stdin` y salida WAV por `stdout` en memoria, sin escritura en disco):

| Frase de prueba (UPV) | Caracteres | Tamaño WAV | Tiempo medido |
| --- | --- | --- | --- |
| «¿Dónde está la Universidad Politécnica de Victoria?» | 51 | 144 426 B | 9.0 ms |
| «La carrera de Ingeniería en Tecnologías de la Información e Innovación Digital forma parte de la oferta pública.» | 112 | 298 362 B | 11.3 ms |
| «El correo de contacto publicado en la portada de Eclass es adm_eclass@upv.edu.mx.» | 81 | 296 724 B | 12.0 ms |

Observación técnica: `espeak-ng --stdout` escribe tamaños de relleno en la cabecera RIFF/data porque la salida estándar no permite retroceder (`seek`). El adaptador normaliza la cabecera en memoria y valida la estructura PCM WAV antes de devolver los bytes.

Límites del ensayo: no había `whisper-server`, `faster-whisper` ni `piper` instalados en este entorno de desarrollo; las pruebas de transporte STT se verificaron contra un servidor HTTP loopback local controlado. La comparativa de precisión STT en español (incluyendo acrónimos como UPV, SIISU, Eclass) y la comparativa de inteligibilidad `eSpeak NG` frente a `Piper`, así como el consumo conjunto de RAM/VRAM con Ollama en Windows 11 + RTX 4060 Ti de 8 GB, quedan pendientes para el equipo objetivo y M9.

## Recomendación y consecuencias

1. Mantener voz local **opt-in** en `apps/backend/voice.py`: si no se configuran `stt_url` ni `tts_command`, la aplicación opera solo por texto sin fallar.
2. Adoptar HTTP loopback compatible con `whisper.cpp` (`/inference`, `/health`) para STT en memoria reutilizando `aiohttp.ClientSession(trust_env=False)`, sin redirecciones ni proxies.
3. Adoptar `eSpeak NG` (`--stdin --stdout`, sin shell ni texto en `argv`) como primera opción operativa de TTS verificable de inmediato, manteniendo la puerta abierta a evaluar `Piper` como alternativa neuronal en el hardware objetivo.
4. Adoptar **pulsar para hablar** como modo inicial de captura en la interfaz, conservando siempre entrada y salida de texto ante cualquier fallo de micrófono, STT, TTS o altavoces.

## Fuentes consultadas (2026-11-20)

- [whisper.cpp (MIT)](https://github.com/ggml-org/whisper.cpp) y documentación de `whisper-server`.
- [faster-whisper (MIT)](https://github.com/SYSTRAN/faster-whisper).
- [eSpeak NG 1.52.0 (GPL-3.0)](https://github.com/espeak-ng/espeak-ng).
- [Piper / piper1-gpl (GPL-3.0)](https://github.com/OHF-Voice/piper1-gpl).

## Ensayo de reconocimiento en Linux

Se compiló whisper.cpp v1.9.5 en CPU con CMake y se usaron los pesos multilingües publicados para whisper.cpp. El proceso escuchó en loopback con cuatro hilos, WAV mono de 16 kHz, salida JSON, sin conversión a archivos y sin timestamps. Las frases técnicas se sintetizaron con eSpeak NG, se remuestrearon mediante FFmpeg en memoria y se transcribieron con el adaptador real.

| Pesos Whisper | Voz de entrada | Ediciones / palabras | Mediana STT (s) | Mediana TTS (s) |
| --- | --- | ---: | ---: | ---: |
| base | es-419 | 21 / 29 | 0.703 | 0.009 |
| base | es | 18 / 29 | 0.706 | 0.010 |
| small-q5_1 | es-419 | 10 / 29 | 3.217 | 0.010 |
| small-q5_1 | es | 11 / 29 | 5.193 | 0.012 |

Cuatro frases por configuración, una corrida por frase y coincidencia de palabras normalizadas sin tildes o puntuación. La prueba compara dos voces sintéticas y dos configuraciones de STT; mide un escenario controlado, con carga variable en el equipo de desarrollo. La edición automática no equivale a inteligibilidad humana. Se usó small-q5_1 y es-419 en la comprobación integrada por mejor resultado de palabras en esta muestra. Quedan pendientes voz natural, ruido, otros motores de TTS y Windows objetivo.

Artefactos:

- [Código fuente de whisper.cpp v1.9.5](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.5), licencia MIT. SHA-256 del archivo fuente descargado: `ff1a9053feb509ff9d7729703355541ae9690073a6b1c40eb692c962e0dc1720`.
- [GGML base y small-q5_1](https://huggingface.co/ggerganov/whisper.cpp/tree/main), derivados de [Whisper MIT](https://github.com/openai/whisper). SHA-256 de base: `60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe`. SHA-256 de small-q5_1: `ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb`.

Con el código fuente extraído se configuró un build CMake de tipo Release y se compiló el objetivo `whisper-server`. La [guía de operación](../operations/local-kiosk.md) especifica su comando. Para reproducir la medición, iniciar cada modelo por separado y ejecutar `uv run --locked --offline python -m evaluation.run_voice_cases --stt-url http://127.0.0.1:8080` con eSpeak NG y FFmpeg instalados.

## Voz neuronal Daniela

Se incorporó Piper 1.8.0 en un entorno independiente como sintetizador local principal configurable. El modelo Daniela es una voz de español argentino. En Linux se sintetizó la misma frase de bienvenida con ambos motores. Piper tardó 1.619 s y produjo 4.946 s de WAV mono a 22.05 kHz. eSpeak NG tardó 0.011 s y produjo 6.769 s. Fue una ejecución por motor con arranque del subproceso incluido. La preferencia de voz, el rendimiento sostenido y Windows siguen por medir con usuarios.

Piper publica el motor bajo GPL-3.0-or-later. La ficha de Daniela identifica el conjunto OpenSLR 61 bajo CC BY-SA 4.0 y la base Lessac. Se conserva la referencia al entrenamiento de larcanio y se mantiene el peso fuera de Git. SHA-256 del ONNX `7ceb1fc0dab349418c5b54a639ae9ee595212d7c9ea422220d8419163d5cc985`. SHA-256 de su configuración `aedbf69647e1d754c62ecf8e0366ca5f16af3e768e3c6b5329af6eb6bde3852b`. [Ficha del modelo en la revisión fijada](https://huggingface.co/rhasspy/piper-voices/blob/e9c8a39444359388adaa94255becb37a5a2b8e51/es/es_AR/daniela/high/MODEL_CARD) · [Piper 1.8.0](https://pypi.org/project/piper-tts/1.8.0/).

## Catálogo de voces

La galería de voz usa Daniela como opción inicial, Claude en español de México y los dos hablantes de Sharvard en español de España. Cada voz sintetiza la misma frase de muestra por el backend local. La opción seleccionada se aplica a la lectura de respuestas durante la sesión. Los modelos se descargan de la misma revisión del repositorio de voces y la preparación comprueba los hashes de ONNX y JSON. [Script de preparación](../../scripts/prepare_presentation.py)

- La ficha de Claude indica un conjunto Apache 2.0. [Modelo y procedencia](https://huggingface.co/rhasspy/piper-voices/blob/e9c8a39444359388adaa94255becb37a5a2b8e51/es/es_MX/claude/high/MODEL_CARD)
- La ficha de Sharvard identifica un conjunto CC BY 3.0 y los hablantes 0 (masculino) y 1 (femenino). [Modelo y procedencia](https://huggingface.co/rhasspy/piper-voices/blob/e9c8a39444359388adaa94255becb37a5a2b8e51/es/es_ES/sharvard/medium/MODEL_CARD)
