# M9 — Evaluación del prototipo

Recuperación mide si llegan los documentos esperados. Fidelidad exige que las afirmaciones y, cuando aplique, su asociación con fechas y personas se deduzcan de esas fuentes. La evaluación de voz mide errores de palabras con frases controladas. La inteligibilidad y el uso sin ayuda se comprueban con personas sin conservar audio. Latencia se mide por etapa y con arranque frío/caliente. El equipo real y el contexto acústico son parte del resultado.

| Enfoque | Señal y límite |
| --- | --- |
| Casos versionados y programas locales | Reproducen estados, referencias, errores de palabras, tiempos y recuperación en hardware identificado. Los resultados no examinan automáticamente todos los hechos. |
| Revisión humana estructurada | Confirma fidelidad, vigencia y uso con visitantes. Requiere responsables y criterios acordados. |
| Marco adicional de evaluación de LLM | Permite métricas de apoyo. Requiere determinar modelo, licencia y operación sin transferencias externas, y no reemplaza el juicio humano. |

El protocolo técnico congela corpus, reserva, configuración de modelo y prompt, mide ensayos locales y deja un resultado reproducible. Para aceptación se necesita acordar límites de latencia, calidad de audio, accesibilidad y montaje con quien opera el kiosco. En sitio se compara calma con ruido y se verifica desconexión de Internet para el sistema completo.

Bibliotecas de prueba consultadas el 2026-11-20. [unittest de Python](https://docs.python.org/3.14/library/unittest.html), [Playwright](https://playwright.dev/docs/intro).
