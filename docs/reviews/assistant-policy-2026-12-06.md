# Verificación del asistente y sus controles

Revisión del 6 de diciembre de 2026. Implementación de la [decisión 0026](../decisions/0026-grounded-assistant-and-safety.md). Se conservaron los cambios previos del README, el indicador de carga y el reporte de proyecto. Sin commits, publicación ni cambios de modelos o credenciales.

## Comportamiento

- Alcance institucional antes del fallback web, con aclaración de temas ambiguos e instituciones homónimas. Añadir «UPV» no autoriza cultura general ni tutoría para resolver tareas.
- Identificación de docentes y materias desde pasajes activos. Cobertura del campo solicitado, conservación de la entidad en seguimientos y separación de planes y créditos. Los datos privados de docentes quedan fuera de la búsqueda.
- Búsqueda académica enfocada por nombre, lectura HTTPS y extracción acotada. Una cita existente no acredita por sí sola pertinencia o vigencia. Los errores de infraestructura no disparan búsquedas.
- Redacción local con IDs de evidencia, controles de valores y verificación semántica. Fallback legible ante redacción inválida o indisponible. No se inventan contactos ni URLs.
- Apoyo local ante riesgos personales con prioridad, tono neutral, lectura automática elegida por el usuario y controles de silencio y detener. El teléfono administrativo no se presenta como recurso de crisis.

## Evidencia automática

| Comprobación | Resultado |
| --- | --- |
| Dependencias | `uv sync --locked --offline`, sin cambios de versiones. |
| Pruebas unitarias | 150 aprobadas, incluyendo el conjunto versionado de políticas, identidad, campos, redacción y controles de seguridad. |
| Pruebas HTTP | 53 aprobadas con catálogo temporal y motores/proveedor simulados; incluyen cabecera, idempotencia, apoyo, voz y reinicio. |
| Captura y controles | 13 pruebas Node aprobadas. |
| Chromium, kiosco | Escritorio 1920 × 1080 y móvil 390 × 844; historial, fuentes y personajes propios. Generación y síntesis simuladas. |
| Chromium, presentación | Sustitución de la tarjeta provisional, movimiento reducido, errores, cancelación y resultados tardíos correctos. |
| Chromium, política | Título y pie contextual, lectura automática del apoyo, silencio, detener, reinicio, alcance y móvil correctos. |
| Chromium, micrófono | Dispositivo sintético; borrador revisable, pistas detenidas, recuperación de denegación y envío explícito. |
| Imports y diff | Imports de CONTRIBUTING y `git diff --check` correctos. |

Logs en `/tmp/upv-assistant-*.log`; capturas en `runtime/browser/`. Los casos de `evaluation/datasets/assistant-policy.json` son técnicos y sintéticos. No contienen conversaciones de visitantes. La prueba de clínica no acredita evaluación clínica: comprueba las rutas y salidas esperadas del programa.

## Comprobaciones con recursos reales

- Qwen 2.5 32B, configurado localmente, convirtió una ficha sintética de materia en un párrafo con sus créditos y contenidos. La revisión semántica lo aceptó. Tiempo de este ensayo: 95,7 segundos.
- Con Tavily ya activado en la configuración, se buscó la institución del doctorado de Said Polanco Martagón. El ensayo encontró diferencias reales: URLs HTTP indexadas, resultados genéricos, perfiles muy extensos y el formato académico con comas de ORCID. Se corrigieron la consulta de identidad, la lectura HTTPS y la extracción enfocada sin aumentar los límites de respuesta.
- Se leyó [el perfil público de ORCID](https://orcid.org/0000-0001-8473-0534). El control de cobertura aceptó su registro de doctorado e institución y rechazó una revista de TecNM que solo mencionaba al docente. No se importó esa página al catálogo.
- Se reprodujo el contenido público ya leído con el catálogo local activo y Qwen real, sin repetir tráfico externo: la consulta terminó como `answered`, con la institución y cita correctas, en 162,92 segundos. Se usó el fallback extractivo; su presentación legible conserva institución, ubicación y periodo publicados. Un ensayo posterior de reformulación alcanzó el límite técnico de 120 segundos y mantuvo el fallback. Estos límites pertenecen al ensayo; el plazo general configurable del producto se conserva.
- Los recursos de apoyo de México se verificaron mediante la herramienta de ayuda local. No se llamó ni se contactó a esos servicios. No se grabó audio de visitantes ni se utilizó el micrófono físico.

Los artefactos de estas comprobaciones están en `runtime/assistant-implementation-baseline/`. Los registros del modelo usan datos sintéticos o contenido académico público; no acreditan precisión universal.

## Ajuste de redacción con Gemma 3 4B

Por solicitud del usuario, la configuración local cambió a `gemma3:4b`, verificando su digest y conservando los embeddings. En la reproducción de una ficha de rectoría, el modelo expandió UPV a una institución inexistente en la evidencia; el control de nombres rechazó el borrador. Se precisaron el contrato de metadatos, la prohibición de completar siglas y el formato directo para cargos. La alternativa local también convierte filas de directorio en oraciones, conservando sus campos. No se relajaron las validaciones.

Una prueba directa con Gemma produjo «El rector es Mtro. Luis Felipe Castillo Cortés.» y obtuvo `supported=true` y `complete=true` en 10,34 segundos. La consulta HTTP completa «Dime quien es el rector de la UPV» devolvió ese dato en prosa, seguido del correo y teléfono publicados y la cita del directorio, en 59,46 segundos. El corpus del prototipo no acredita la vigencia actual del cargo. Los tiempos corresponden a ensayos individuales, no a promedios ni a una mejora de latencia demostrada. Artefactos locales en `runtime/gemma-trial/`.

Verificación posterior: 152 pruebas unitarias y 53 HTTP aprobadas; 11 pruebas de conversación y composición repetidas tras el ajuste final de instrucciones, aprobadas. Se incluyen regresiones para directorios con campos adicionales, expansión inventada de instituciones e IDs incrustados en la prosa. El kiosco se reinició con el código actualizado.

## Correcciones tras comparar Gemma y Qwen3

La comparación inicial usó 24 preguntas idénticas por modelo, sin web, con catálogo activo y sesiones HTTP aisladas. El modelo instalado era `qwen3:8b`, no 6B. Qwen agotó los 128 tokens de selección en pensamiento y devolvió contenido final vacío. Se confirmó con una repetición directa: `done_reason=length`, 128 tokens y contenido vacío; con `think:false` produjo selección válida en 6,05 segundos. El adaptador solicita ahora ese modo para todas las llamadas estructuradas, sin cambiar `.env`, el modelo activo ni los embeddings.

Se corrigieron la contextualización mediante título y periodo de versiones activas citadas, la comparación de abreviaturas académicas y el límite de nombres institucionales; la pregunta no se convierte en evidencia. Se exige conservar la formación en perfiles de identidad docente y los programas enumerados. Se bloquea cambiar o introducir monedas. Las descripciones de carrera usan objetivo y perfil profesional publicados y excluyen la visión aspiracional; los nombres parciales de materias solicitan precisión. Un directorio de otro responsable no acredita la persona ni el año de inicio preguntados. Se eliminaron duplicaciones de ofertas contenidas en listas anteriores y el ejemplo de prompt específico del rector, manteniendo instrucciones comunes.

Verificación automática final: 159 pruebas unitarias, 53 HTTP, imports y `git diff --check` aprobados. Durante la integración se repitieron las 24 consultas por modelo: cero errores HTTP con ambos. Después de los últimos ajustes se repitieron explicación de Mecatrónica, oferta educativa y materia ambigua con ambos modelos: seis consultas adicionales, todas HTTP 200. La explicación del programa pasó redacción y verificación con Gemma en 23,57 segundos y Qwen en 66,81; ambos pidieron precisar la asignatura de Programación. La oferta conservó los programas y terminó en 42,95 y 91,47 segundos, respectivamente. Los artefactos están en `runtime/assistant-corrections-2026-12-06/`. La batería usa límites técnicos de 90 segundos por llamada y 150 por consulta; no altera el plazo general del producto.

Los guardrails de alcance y riesgos se mantienen; los casos con apoyo local no acreditan sensibilidad clínica. El catálogo sigue siendo el del prototipo: las respuestas no verifican hechos institucionales actuales. Una salida HTTP correcta no demuestra fidelidad universal. Qwen sigue siendo lento en este equipo, y Gemma puede intentar reformulaciones inválidas: una prueba cambió la moneda del examen y se conservó la alternativa respaldada. La abstención y la presentación extractiva siguen siendo necesarias. Se conservó Gemma como modelo configurado y se reinició el kiosco para cargar los cambios. No se hicieron commits ni publicación.

## Límites de aceptación

La latencia de Qwen 32B sigue siendo elevada; los tiempos anteriores no son promedios ni medidas de todas las rutas. La salida legible permanece como alternativa cuando falla la reformulación. La sensibilidad de la detección de riesgo, las falsas alarmas y la calidad de respuestas requieren evaluación independiente y revisión humana antes de uso final. No se verificó Windows ni una instalación limpia. Actualizar backend e interfaz juntos y reiniciar el kiosco para cargar el nuevo código.

## Perfiles y siglas sin referencia

Las capturas posteriores mostraron los perfiles de José Fidencio López Luna y Marco Aurelio Nuño Maganda en la alternativa extractiva. Se mejoró esa presentación local: verbo directo, grados expandidos conservadoramente y contacto separado. Se corrigió además la comparación de «M. y Dr. en», que debe exigir y admitir ambos grados, no perder la maestría. No se incorporaron instituciones otorgantes ni otros hechos nuevos.

La consulta «que es CAI» no encontró referencias a CAI ni definiciones de esa sigla en las fuentes LaTeX o los pasajes activos revisados. Se mantiene la falta de respuesta factual, pero se solicita específicamente el nombre completo o área, sin presentar automáticamente el término como ajeno a la UPV. No se inventó una expansión ni se consultó la web. Resolver el significado requiere una referencia documental verificable.

Se repitieron las tres preguntas de las capturas con Gemma real, catálogo activo y sin web: ambos perfiles conservaron formación y correo; CAI pidió aclaración sin llamadas al modelo. Artefacto local en `runtime/profile-acronym-review/real-gemma.jsonl`. La separación final del contacto se comprobó en las regresiones. Resultado final: 165 pruebas unitarias, 54 HTTP y los 42 casos de trámites aprobados. Estas comprobaciones no acreditan vigencia institucional ni exactitud universal. El kiosco se reinició con Gemma conservado como modelo configurado.
