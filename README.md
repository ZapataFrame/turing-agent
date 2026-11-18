# UPV Kiosk

Prototipo de kiosco conversacional por voz sobre la Universidad Politécnica de Victoria, con un personaje animado mediante LivLiv Player y un LLM local servido por Ollama.

**Estado:** fase 0 de base documental completada por indicación del usuario; siguientes milestones detallados en el [roadmap](ROADMAP.md), con investigación de fundamentos y alternativas antes de implementar cada etapa. No existe todavía una aplicación ejecutable ni se han validado modelos, voz o rendimiento.

## Conocimiento del prototipo

El corpus RAG será sintético por decisión del proyecto. Durante las pruebas constituye la fuente de verdad del asistente: este debe responder con base en los documentos recuperados y abstenerse si no contienen la respuesta. Esto permite desarrollar recuperación, citas y conversación antes de integrar fuentes universitarias.

Los documentos sintéticos deben identificarse en sus metadatos y en la documentación. No representan información oficial de la UPV. Una respuesta basada en ese corpus es correcta para la prueba, sin constituir una validación institucional. No se usarán personas reales para fabricar datos sensibles ni enlaces oficiales ficticios.

## Decisiones confirmadas

- Formato de kiosco con comunicación por voz.
- LivLiv Player para representación visual y sincronización labial.
- Ollama como servicio local del LLM.
- Corpus sintético temporal, sustituible por fuentes oficiales más adelante.
- Estructura de directorios aprobada; `.gitkeep` conserva carpetas vacías.

## Arquitectura propuesta

```text
Voz → STT → validación de entrada → recuperación RAG
    → Ollama (system prompt + historial de sesión + evidencia)
    → validación de respuesta → texto con referencias
                             → TTS → LivLiv Player
```

La ingesta y actualización del índice se ejecutan separadamente de la conversación. Ollama no sustituye al STT, TTS o motor de recuperación. El system prompt se incorpora a la petición al modelo; las guardas se aplican a entrada, recuperación y salida.

## Tecnologías candidatas

| Área | Elección o candidato | Estado |
| --- | --- | --- |
| Avatar | LivLiv Player | Confirmado; versión y personaje pendientes |
| LLM | Ollama | Confirmado; modelo y cuantización pendientes |
| Interfaz | TypeScript + Vite; React opcional | Propuesto |
| Backend | Python + FastAPI | Propuesto |
| STT | faster-whisper | Por evaluar en el hardware real |
| TTS | Piper u otra alternativa local con español | Por evaluar calidad y licencias de voces |
| Recuperación | Qdrant local; comparar con opción más simple | Por evaluar |
| Evaluación | Casos revisados por personas; Ragas opcional | Propuesto |

No se han instalado estas dependencias. Se fijarán versiones y lockfiles al crear la aplicación. El código de LivLiv y los personajes tienen condiciones de licencia distintas.

## Estructura

| Ruta | Responsabilidad |
| --- | --- |
| `apps/kiosk/` | Interfaz, adaptador de avatar y controles |
| `apps/backend/` | API, conversación, RAG, voz y políticas |
| `ingestion/` | Carga, normalización y actualización de documentos |
| `config/` | Configuración sin secretos y registro de fuentes |
| `prompts/` | Instrucciones versionadas |
| `tests/` | Pruebas unitarias, de integración y de extremo a extremo |
| `evaluation/datasets/` | Casos y corpus sintéticos pequeños versionados |
| `evaluation/reports/` | Informes seleccionados de evaluación |
| `docs/` | Investigación, arquitectura, decisiones y operación |
| `assets/avatars/` | Recursos autorizados y atribuciones |
| `scripts/` | Herramientas reproducibles de desarrollo |
| `deploy/` | Arranque, despliegue y recuperación del kiosco |

## Preparación y ejecución

Actualmente no hay comandos de instalación o arranque de la aplicación. Las instrucciones verificadas se añadirán cuando exista la implementación. No es necesario descargar modelos para revisar este esqueleto.

Los archivos generados se guardarán por defecto en `runtime/`, ignorado por Git. Modelos y almacenes externos también podrán ubicarse fuera del repositorio mediante configuración. No versionar audio de visitantes, secretos, índices reconstruibles o pesos de modelos.

## Documentación

- [Reglas para agentes](AGENTS.md)
- [Plan y criterios de aceptación](ROADMAP.md)
- [Cómo contribuir](CONTRIBUTING.md)
- [Política del corpus sintético](docs/decisions/0001-synthetic-corpus.md)
- [Equipo candidato, avatar y alcance para revisión](docs/operations/project-baseline.md)

## Decisiones pendientes

Confirmación del equipo candidato (Ryzen 7 5800X, 32 GB de RAM, RTX 4060 Ti de 8 GB, Windows 11 Pro y pantalla MSI G273 a 1920 × 1080); montaje, controles y audio definitivo; pruebas acústicas en sitio; STT/TTS y modelo Ollama; aprobación del alcance temático y condiciones offline; diseño del jaguar personalizado o elección temporal y verificación de derechos; administración y actualización del corpus; objetivos de latencia; licencia del proyecto. El detalle y la propuesta de alcance están en la [base del proyecto](docs/operations/project-baseline.md).

## Referencias técnicas

- [LivLiv Player](https://github.com/livliv-dev/player) y [API](https://github.com/livliv-dev/player/blob/main/API.md).
- [Licencia de personajes](https://github.com/livliv-dev/player/blob/main/characters/LICENSE.md).
- [Documentación local de Ollama](https://docs.ollama.com/faq).
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper).
- [Piper](https://github.com/OHF-Voice/piper1-gpl).
- [Búsqueda híbrida de Qdrant](https://qdrant.tech/documentation/search-tuning/hybrid-search/).

Las referencias respaldan la investigación; no prueban una integración ejecutada en este proyecto.
