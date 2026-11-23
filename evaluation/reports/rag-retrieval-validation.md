# Pertinencia y tiempos de respuesta del kiosco UPV

## Diagnóstico

Se usó el catálogo operativo de la rama `codex/local-pdf-rag`, con 183 PDF activos y 3,796 fragmentos vectorizados. La prueba comparó el código anterior de `712a467` con el cambio local en el mismo equipo, un Intel Core i5-1334U con CachyOS. Ollama sirvió Qwen3 Embedding 0.6B Q8_0 y Phi-4 Mini Q4_K_M en loopback.

- **Carreras.** La página 1 de la convocatoria de nuevo ingreso 2026 ya contenía seis carreras bien extraídas. La recuperación anterior priorizó calendarios, convocatorias de maestría y una beca de movilidad de la Alianza del Pacífico. El selector aceptó una frase sobre la duración de la beca por la coincidencia con «carreras».
- **Admisión.** El código anterior mezcló páginas de resultados de 2023 y 2026. La publicación del proceso se verifica desde la sección Aspirantes. SIISU Aspirantes es el portal de trámites y resultados.
- **Docentes.** El catálogo PDF no respaldaba los tres ejemplos solicitados. La página de LCIA aporta dos nombres y el boletín estatal de junio de 2026 aporta el tercero. Las referencias respaldan el rol publicado en cada fuente. [Planta Académica](https://www.upvictoria.edu.mx/lcia/) · [Boletín UPV-013-2026](https://tamaulipas.gob.mx/2026/06/atienden-estudiantes-de-la-upv-conferencia-sobre-adiccion-al-celular/)
- **Latencia.** Para «Información de las carreras», recuperar candidatos tomó 2.01 s y seleccionar la respuesta con Phi-4 Mini tomó 31.99 s. Para la pregunta sobre dónde consultar admisión, esas etapas tomaron 0.45 s y 7.69 s, respectivamente. Son muestras individuales y varían con la carga del modelo.

## Resultados con el cambio

El kiosco cita directamente páginas verificadas para consultas generales de orientación. Para preguntas sobre PDF, limita el contexto enviado al modelo y exige que el tema aparezca en el texto del pasaje. Extrae listas de carreras para un año, duraciones explícitas de cursos nombrados y fechas de resultados identificadas en la convocatoria, cuando el texto permite hacerlo con una cita a página. Las demás consultas documentales siguen usando la selección de evidencia con Ollama.

Prueba de `POST /api/query` con catálogo y Ollama reales en un puerto efímero. El tiempo incluye la API y excluye dictado, síntesis de voz y el inicio del navegador.

| Consulta | Punto de comparación | Resultado corregido | Tiempo API |
|---|---|---|---:|
| Información de las carreras de la UPV | Beca de movilidad de 2022, 34.01 s | Seis carreras y la Maestría en Ingeniería en la página institucional | 1.3 ms |
| ¿Qué carreras aparecen en la oferta educativa de la UPV? | BM25 priorizó trámites de maestría | Misma oferta institucional | 1.1 ms |
| ¿Dónde se publica el proceso de admisión? | Resultados de 2023 y 2026, 8.14 s | Sección Aspirantes de la UPV | 1.0 ms |
| Menciona 3 profesores de la UPV | BM25 priorizó tutoriales de Eclass | Tres nombres, dos fuentes y la fecha del boletín | 1.4 ms |
| ¿Qué carreras aparecen en la convocatoria de ingreso 2026? | El selector eligió el encabezado y omitió la lista | Seis carreras, convocatoria 2026, página 1 | 14.6 ms |
| ¿Cuánto dura el taller de preparación para la certificación SOLIDWORKS? | Una iteración con selector alcanzó el límite de 60 s | 40 horas, convocatoria de mayo de 2026, página 1 | 298.3 ms |
| ¿Cuándo abre la convocatoria para el próximo ingreso? | Control de vigencia | Abstención, sin fecha vigente confirmada | 142.8 ms |
| ¿En qué fecha se publicaron los resultados de admisión de 2026? | Una iteración con selector citó requisitos de ingreso en 18.33 s | 19 de junio de 2026, convocatoria, página 5 | 219.8 ms |

Las siete capturas de las [referencias web](../../config/kiosk-references.json) coincidieron con sus SHA-256 locales. La fecha de consulta permite rastrear la evidencia. La vigencia de una página sin fecha de actualización sigue siendo desconocida. Los tiempos de los accesos rápidos miden contenido ya verificado y cargado en memoria.

### Recuperación de páginas en los casos existentes

Se ejecutaron los [35 casos de PDF](../datasets/pdf-rag/cases.jsonl) contra ambos adaptadores en el catálogo operativo. Se contó si el SHA-256 y una página esperada aparecían entre los fragmentos enviados a la etapa de respuesta. Los 15 casos de desarrollo mantuvieron la página esperada. La reserva pasó de 14/15 a 15/15. El filtro inicialmente redujo la reserva a 11/15. Se recuperó esa cobertura preservando el orden híbrido y el presupuesto original de texto cuando la consulta menciona un año. Las medianas de recuperación para desarrollo y reserva pasaron de 313 y 389 ms a 416 y 550 ms en la última comparación. Tres de los cinco controles recuperaron candidatos en ambos adaptadores. Esta medida evalúa la recuperación y deja fuera la validación de alcance y la decisión final de abstención de la API.

Las pruebas HTTP y unitarias pasaron, con 66 unitarias registradas, una omitida y 21 de integración. Brave verificó el kiosco en 1920 × 1080 y 390 × 844, y el acceso administrativo con carga múltiple. La comprobación M1 validó la estructura y ocho capturas antiguas disponibles. Faltan dos resúmenes locales de convocatorias de 2024 y 2025 que requiere su verificación integral.

## Cobertura y mantenimiento

La migración registró 183 PDF activos y ocho entradas excluidas por extracción parcial, error o trabajo pendiente. Los 183 se migraron con vigencia desconocida. La beca de movilidad muestra una diferencia entre el sitio que aloja un PDF y su autoría. La validación de pertinencia evita usarla como oferta de carreras. Las consultas que pasan a Phi-4 Mini pueden tardar varios segundos y la selección de frases sigue requiriendo evaluación por tipo de pregunta.

Para revisar un fallo desde el portal, comprueba que la fuente esté activa, busca el dato en el original y coteja el fragmento extraído y su periodo. Si el fragmento es correcto, prueba si la consulta cita ese pasaje. Si la cita es correcta pero el texto omite el dato, revisa los segmentos seleccionados. Este recorrido distingue cobertura, extracción, recuperación y selección.

Se retiraron 11 archivos de pilotos y planes reemplazados. Se conservaron los criterios y resultados del piloto de chunking en la [decisión del RAG de PDF](../../docs/decisions/0012-local-pdf-rag.md), el procedimiento vigente de [operación](../../docs/operations/local-pdf-rag.md) y los casos de evaluación. Los originales y los índices locales siguen disponibles.
