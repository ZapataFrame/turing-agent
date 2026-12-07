# Verificación de consultas de trámites

Revisión del 6 de diciembre de 2026. Implementación de la [decisión 0027](../decisions/0027-source-bound-procedure-guides.md). Se conservaron los cambios anteriores del usuario y el modelo configurado `gemma3:4b`. No se hicieron commits ni publicaciones y no se modificaron los PDF del corpus.

## Cambios

El reconocimiento cubre 34 nombres de trámites y servicios administrativos presentes en el inventario técnico, además de conservar los recorridos previos de becas y pagos. La recuperación vincula los pasos huérfanos al apartado padre y conserva las fuentes activas, requisitos, condiciones, periodo y orden. Constancia, kárdex y certificado se presentan por separado. Las traducciones, duplicados, reactivación y continuidad no se sustituyen por otros procedimientos.

Las guías documentales no pasan por el redactor. El modelo no completa plazos, firmas, contactos ni requisitos. Las tarifas no se presentan como pasos; los formatos o requisitos aislados se muestran como cobertura parcial. Las consultas excesivas y versiones incompatibles piden precisión. El metadato interno no cambia el JSON público y se conserva al combinar preguntas.

## Evidencia

- 163 pruebas unitarias aprobadas, incluidas las nuevas regresiones de apartado padre, pasos, separación de plazos, tarifa sin procedimiento, aliases y retirada de fuentes.
- 54 pruebas HTTP aprobadas. La nueva regresión comprueba fuentes, idempotencia, ausencia de metadatos internos en el JSON y respuesta de constancia y kárdex sin selección del modelo.
- 42 casos contra el catálogo activo aprobados con `uv run --locked --offline python -m evaluation.run_procedure_checks`. Incluyen 34 nombres, dos combinaciones, becas, pagos, costo de constancia, plazo de kárdex, tarifa sin pasos y petición de más de dos trámites. El modelo de selección/verificación está bloqueado; la composición anterior de pagos se simula mediante fallback. No hay web, audio ni inferencia real en este ensayo.
- Tres consultas en instancias HTTP aisladas con la configuración real de Gemma, sin web ni audio: constancia y kárdex, plazo de kárdex y duplicado de título. Todas respondieron correctamente según los criterios del catálogo; las guías no requieren generación del modelo.
- Imports de CONTRIBUTING y `git diff --check` correctos. Kiosco reiniciado con la implementación actualizada.

El conjunto reproducible está en `evaluation/datasets/procedures.json`. Las respuestas y citas quedan en `runtime/procedure-evaluation/http.json`; las tres comprobaciones con configuración real, en `runtime/procedure-evaluation/real-config.json`. No contienen grabaciones ni conversaciones de visitantes.

## Cobertura parcial y aceptación pendiente

Los casos técnicos admiten información parcial explícita. En el corpus actual faltan pasos completos para constancia de competencias, emisión del programa de estudios, duplicado de título, análisis de casos y traducciones. Certificado, cambio de carrera, equivalencia, revalidación y bajas tienen requisitos o tiempos, pero no un procedimiento exhaustivo. Seguro de accidente y movilidad también necesitan ampliar sus instrucciones documentadas. Estos vacíos deben cubrirse con fuentes verificadas, no con texto inventado.

Las tarifas y fechas corresponden al corpus del prototipo, sujeto a la decisión 0015; no acreditan vigencia institucional. Las pruebas no certifican que el inventario incluya todos los trámites de la universidad ni aceptación final con visitantes o en Windows. Los nuevos documentos y variantes de lenguaje deben incorporarse al conjunto de evaluación. No se incorporaron páginas web al catálogo ni se enviaron solicitudes, correos o datos de alumnos.
