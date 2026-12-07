# 0026 — Asistente fundamentado, alcance UPV y apoyo local

Aceptada el 6 de diciembre de 2026 por solicitud del usuario. Amplía las decisiones 0013, 0016, 0017 y 0018.

## Problema

El selector reproducía segmentos y la composición solo elegía un plan de presentación. Una coincidencia con el nombre de un docente podía confundirse con cobertura de su formación. El fallback admitía búsquedas generales; una cita válida no comprobaba pertinencia ni actualidad. No existía una ruta específica de apoyo ante situaciones de riesgo.

## Recorrido

La seguridad personal precede a privacidad, contexto, alcance institucional, recuperación, cobertura específica y búsqueda web opt-in. Se mantienen una sesión por kiosco, cancelación, correlación y resultados tardíos invalidados. La inferencia permanece local. Las conversaciones y el audio no se escriben en archivos.

El alcance comprende orientación UPV, perfiles profesionales públicos y contenido, créditos y condiciones publicados de materias. No incluye resolver tareas ni consultas de cultura general. Las reglas exigen un tema y contemplan instituciones homónimas: añadir «UPV» no autoriza un tema ajeno. Los nombres de docentes y materias proceden de pasajes activos y su caché se invalida al cambiar de generación. Los seguimientos conservan solo la entidad del turno institucional inmediatamente anterior.

## Evidencia y redacción

La cobertura se evalúa sobre el dato pedido, no solo sobre la existencia de resultados. La institución de un grado debe estar respaldada; el empleador no acredita dónde se cursó. Los créditos se leen como tales, sin convertir horas. El contenido de una materia se separa por filas o encabezados y se pide precisión ante planes incompatibles.

Tavily solo recibe preguntas públicas admitidas y sin cobertura local. El adaptador aplica además su propia barrera de alcance. Se permiten sitios institucionales y, para personas identificadas en el catálogo, dominios académicos como ORCID, TecNM y universidades mexicanas. La página leída debe corresponder a la institución o a la identidad académica completa. Los snippets no son evidencia. Las consultas de actualidad requieren vigencia acreditada; las noticias institucionales necesitan fecha y lugar. Las páginas no se incorporan al catálogo.

Para formación de docentes, la búsqueda usa el nombre público exacto y el campo solicitado. Prioriza coincidencias de identidad y perfiles académicos antes de limitar la lectura a dos páginas. Los alias HTTP de dominios admitidos solo se prueban mediante su equivalente HTTPS en Extract; la URL final debe corresponder a una seleccionada. La extracción incluye `query` y `chunks_per_source: 3` para evitar cargar perfiles completos muy extensos, conservando el límite de respuesta y de evidencia. [Contrato oficial de Extract](https://docs.tavily.com/documentation/api-reference/endpoint/extract).

Ollama selecciona evidencia y verifica que conteste la entidad, el dato y el periodo solicitados. El redactor devuelve párrafos con identificadores de bloques verificados. El backend comprueba estructura, IDs, cifras, contactos, nombres y condiciones; un segundo contexto verifica respaldo y suficiencia. Los enlaces y citas se construyen desde registros del backend. Si falla la redacción o su validación, se conserva una versión extractiva legible; si falta evidencia, se indica la parte no confirmada. La clasificación, la selección y la verificación siguen siendo falibles: las pruebas no garantizan ausencia de alucinaciones.

El contrato de redacción separa explícitamente los identificadores de evidencia de la prosa y prohíbe expandir siglas o completar instituciones. La respuesta prioriza el dato solicitado y puede omitir campos accesorios, conservando condiciones y limitaciones pertinentes. Ante un borrador rechazado, las filas de directorio con área y responsable se presentan mediante oraciones locales, conservando contactos y campos adicionales; esta transformación no acredita la vigencia del directorio.

Las llamadas estructuradas solicitan `think:false`, conforme al [control de pensamiento de Ollama](https://docs.ollama.com/capabilities/thinking), para que Qwen3 no consuma el presupuesto de salida exclusivamente en razonamiento. Esto no cambia el modelo ni los embeddings configurados. El redactor y su verificador reciben también el nombre de la institución del kiosco y el título y periodo registrados de las versiones activas citadas. La pregunta del visitante no amplía los valores permitidos. Estos metadatos contextualizan la respuesta, pero no prueban que un hecho ocurriera en el periodo del documento ni que siga vigente.

La comparación léxica admite expansiones de abreviaturas académicas reconocidas, conservando los controles de nombres, cifras, contactos y condiciones. Una presentación de identidad docente debe conservar la formación publicada. Las explicaciones generales de una carrera recuperan pasajes descriptivos del programa, excluyendo referencias bibliográficas y filas de asignaturas como único respaldo; la cobertura exige contenido profesional o formativo. Consultar un cargo con un nombre no respaldado o sin el año de inicio solicitado no se satisface con una fila de otro responsable. La oferta omite listas de programas ya contenidas en una lista anterior y el redactor dispone de hasta dieciséis párrafos para no truncar enumeraciones.

El objetivo del plan y el perfil profesional explícitos del programa pueden leerse directamente, como los demás campos estructurados, y después reformularse con verificación. La visión aspiracional no se utiliza como descripción de logros actuales. Los nombres parciales de materias que coinciden con asignaturas publicadas producen una aclaración con esos nombres y una petición de carrera o versión del plan. Una comprobación determinista conserva todos los nombres de programas enumerados y rechaza monedas introducidas o cambiadas durante la redacción, incluso cuando la cifra coincide.

La presentación local de perfiles docentes también expande abreviaturas académicas publicadas. «M. y Dr. en» se conserva como maestría y doctorado en la misma área, sin atribuir institución otorgante ni añadir grados. La formación se presenta en prosa y el contacto en un párrafo separado. Las preguntas breves de definición que no pueden identificarse dentro del alcance piden el nombre completo o área del término consultado; no se expanden siglas por conjetura ni se dispara una búsqueda web por esa ambigüedad.

## Apoyo ante riesgos personales

Suicidio, autolesiones, amenazas de violencia, abuso o violencia sexual y posibles urgencias médicas reciben orientación breve y neutral hacia ayuda humana. Las señales explícitas usan plantillas locales sin depender de Ollama, PDF o Internet. Las señales ambiguas pueden usar clasificación local con límite de cinco segundos; ante fallo, se ofrece apoyo local. Se distinguen consultas académicas, expresiones figuradas, preocupación por terceros y duelo. Las reglas no constituyen una evaluación clínica y requieren revisión humana.

Los contactos de México se verificaron mediante la herramienta de ayuda local el 6 de diciembre de 2026; su procedencia, región y revisión se registran en `config/safety-resources.json`. El modelo no genera teléfonos. Si falta el recurso o no se puede leer, se mantiene el apoyo y la orientación a ayuda presencial sin inventar contactos. Revisar estos recursos antes de una instalación o entrega. Los textos se basan en [NIMH](https://www.nimh.nih.gov/health/publications/5-action-steps-to-help-someone-having-thoughts-of-suicide).

Por elección expresa del usuario, el apoyo se lee automáticamente con la voz seleccionada, respetando silencio y detener. No incorpora bromas, muletillas o el papel ficticio del personaje. Se oculta el pie administrativo de la UPV; no se presenta como servicio de crisis. No se inician llamadas, avisos ni contactos automáticos.

## Contrato y verificación

El JSON y su versión `1.0.0` se conservan. La cabecera `X-Kiosk-Response-Kind` distingue `standard`, `out_of_scope` y `safety`; el cliente usa `standard` si está ausente. La categoría se guarda solo como metadato efímero del resultado y del contexto de sesión. Los apoyos y redirecciones usan `needs_clarification`, sin citas artificiales. La cabecera se conserva en reintentos idempotentes. Backend e interfaz deben actualizarse juntos para mostrar la presentación contextual.

Los casos versionados están en `evaluation/datasets/assistant-policy.json`. Se requieren pruebas de controles, HTTP, reproducción, silencio, cancelación, nueva sesión, falsas alarmas y móvil. Distinguir simulación, inferencia real con datos técnicos y aceptación en el equipo final. La latencia del modelo configurado debe medirse: el primer ensayo sintético de redacción con Qwen 2.5 32B tardó aproximadamente 96 segundos y no representa todos los tiempos del sistema.
