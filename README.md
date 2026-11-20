# UPV Kiosk

Prototipo de kiosco conversacional por voz sobre la Universidad Politécnica de Victoria, con un personaje animado mediante LivLiv Player y un LLM local servido por Ollama.

**Estado:** base documental y contratos integrados por PR #13/#14; M1 avanza con diez documentos públicos, un catálogo trazable y revisión de contenido pendiente, según el [roadmap](ROADMAP.md). No existe todavía una aplicación ejecutable ni se han validado modelos, voz o rendimiento.

## Conocimiento del prototipo

El corpus RAG se construirá únicamente a partir de información pública real y verificable por instrucción del usuario del 2026-11-18. Se priorizarán el sitio de la UPV y las partes públicas de SIISU/Eclass, junto con documentos institucionales públicos pertinentes. El asistente deberá responder con base en documentos recuperados y abstenerse si no contienen evidencia suficiente.

La [decisión 0004](docs/decisions/0004-m1-scope-and-tentative-dates.md) registra las respuestas de alcance y la aclaración del 2026-11-20: matrículas fuera del alcance, correos institucionales públicos sin verificar identidad estudiantil y estimaciones históricas etiquetadas como no confirmadas. La propuesta de [estimación histórica](docs/research/m1-admission-history.md) conserva el método y sus fuentes. Su incorporación requiere revisión.

Cada documento deberá conservar fuente, URL, entidad publicadora, versión, consulta y vigencia. No se accederá a contenido con inicio de sesión ni a información privada. Los ejemplos ficticios anteriores son antecedentes didácticos, separados del corpus activo. Aún no hay corpus público final incorporado ni validación institucional de respuestas.

## Decisiones confirmadas

- Formato de kiosco con comunicación por voz.
- LivLiv Player para representación visual y sincronización labial.
- Ollama como servicio local del LLM.
- Corpus de información pública real; sustituye la decisión anterior de inventar conocimiento universitario.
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
| `evaluation/datasets/` | Casos y corpus públicos pequeños versionados |
| `evaluation/reports/` | Informes seleccionados de evaluación |
| `docs/` | Investigación, arquitectura, decisiones y operación |
| `assets/avatars/` | Recursos autorizados y atribuciones |
| `scripts/` | Herramientas reproducibles de desarrollo |
| `deploy/` | Arranque, despliegue y recuperación del kiosco |

## Preparación y ejecución

Actualmente no hay comandos de instalación o arranque de la aplicación. Las [comprobaciones de artefactos M1](CONTRIBUTING.md#comprobaciones-de-artefactos-m1) tienen un entorno separado, versiones fijadas y comandos verificados; no acreditan funcionamiento del kiosco. Las instrucciones verificadas se añadirán cuando exista la implementación. No es necesario descargar modelos para revisar este esqueleto.

Los archivos generados se guardarán por defecto en `runtime/`, ignorado por Git. Modelos y almacenes externos también podrán ubicarse fuera del repositorio mediante configuración. No versionar audio de visitantes, secretos, índices reconstruibles o pesos de modelos.

## Documentación

- [Reglas para agentes](AGENTS.md)
- [Plan y criterios de aceptación](ROADMAP.md)
- [Cómo contribuir](CONTRIBUTING.md)
- [Política vigente de fuentes públicas](docs/decisions/0003-public-knowledge-corpus.md)
- [Cuestionario respondido de alcance y offline](docs/architecture/m1-scope-questionnaire.md)
- [Alcance acordado y requisito offline](docs/architecture/m1-scope-and-offline.md)
- [Contratos de consulta y respuesta](docs/architecture/m1-query-response-contract.md)
- [Sesión y cancelación](docs/architecture/m1-session-and-cancellation.md)
- [Mantenimiento manual del corpus](docs/operations/corpus-maintenance.md)
- [Registro de revisión del corpus](docs/architecture/m1-corpus-review.md)
- [Fuentes públicas ampliadas y comprobación TLS](docs/research/m1-public-source-refresh.md)
- [Inspección inicial de fuentes públicas](docs/research/m1-public-source-survey.md)
- [Equipo candidato, avatar y alcance para revisión](docs/operations/project-baseline.md)

## Decisiones pendientes

Confirmación del equipo candidato (Ryzen 7 5800X, 32 GB de RAM, RTX 4060 Ti de 8 GB, Windows 11 Pro y pantalla MSI G273 a 1920 × 1080); montaje, controles y audio definitivo; pruebas acústicas en sitio; STT/TTS y modelo Ollama; ampliación del alcance inicial, elaboración de rangos estimados con fuentes y validación del requisito offline ya acordado; diseño del jaguar personalizado o elección temporal y verificación de derechos; administración y actualización del corpus; objetivos de latencia; licencia del proyecto. El detalle y la propuesta de alcance están en la [base del proyecto](docs/operations/project-baseline.md).

## Referencias técnicas

- [LivLiv Player](https://github.com/livliv-dev/player) y [API](https://github.com/livliv-dev/player/blob/main/API.md).
- [Licencia de personajes](https://github.com/livliv-dev/player/blob/main/characters/LICENSE.md).
- [Documentación local de Ollama](https://docs.ollama.com/faq).
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper).
- [Piper](https://github.com/OHF-Voice/piper1-gpl).
- [Búsqueda híbrida de Qdrant](https://qdrant.tech/documentation/search-tuning/hybrid-search/).

Las referencias respaldan la investigación; no prueban una integración ejecutada en este proyecto.
