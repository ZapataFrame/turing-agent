# Contribuir

## Antes de cambiar código

Leer [AGENTS.md](AGENTS.md), [ROADMAP.md](ROADMAP.md) y el [arranque del kiosco](README.md#arranque-diario). Las comprobaciones de artefactos M1 y las pruebas de la aplicación tienen comandos propios.

Revisar `git status` y el diff antes de editar. Trabajar en cambios pequeños con un objetivo concreto. No sobrescribir cambios ajenos ni incluir archivos ajenos al objetivo.

## Organización

- Interfaz y adaptación de LivLiv en `apps/kiosk/`.
- API, sesión, RAG y voz en `apps/backend/`.
- Administración del catálogo en `apps/knowledge_admin/`, servida por el kiosco en `/admin/`.
- Preparación de documentos en `ingestion/`; instrucciones del LLM en `prompts/`.
- Casos y corpus pequeños del prototipo, con procedencia externa registrada en `evaluation/datasets/`.
- Documentar decisiones con contexto, alternativas, motivo y consecuencias en `docs/decisions/`.
- Documentar arranque y recuperación en `docs/operations/` cuando existan procedimientos reales.

## Corpus de prototipo

Desde el 2026-11-27 se admite contenido público, aportado por el usuario y elaborado para completar el escenario, conforme a la [decisión 0015](docs/decisions/0015-prototype-document-corpus.md). La aceptación documental evalúa cobertura, coherencia, extracción y trazabilidad de la versión seleccionada; no exige que todos los datos sean institucionalmente reales. Registrar identidad, versión, hash y procedencia en un manifiesto externo, sin exigir avisos dentro del PDF. Conservar `official_public` solo para originales públicos y clasificar los documentos mixtos o elaborados según su origen. Las URLs y contactos atribuidos a personas reales requieren respaldo; no acceder a información privada de SIISU/Eclass ni recopilar matrículas individuales. Mantener abstención ante información ausente y casos de desarrollo/reserva separados. Las decisiones 0003/0004 quedan como antecedentes para este prototipo y siguen orientando la verificación de afirmaciones presentadas como institucionalmente reales. El cambio documental no activa el lote ni modifica los esquemas, filtros o pruebas del catálogo público existente.

## Dependencias y configuración

Cada milestone debe comenzar con investigación documentada en `docs/research/`: conceptos fundamentales, entradas/salidas y papel en el sistema, alternativas de herramientas o tecnologías, fuentes primarias, versiones, licencias y criterios de comparación. Usar el formato y las tareas del [roadmap](ROADMAP.md); registrar la decisión antes de introducir dependencias permanentes y separar lo investigado de lo implementado y validado.

Al introducir un runtime, definir su versión compatible, manifiesto y lockfile correspondiente. Justificar servicios adicionales y comprobar las licencias de código, personajes, modelos y voces por separado. Documentar las variables de entorno con valores de ejemplo; nunca publicar secretos. `.env.example` se puede versionar.

No instalar skills ni activar integraciones externas como parte incidental de un cambio. La selección de una skill no la convierte en dependencia del producto.

## Verificación

Las pruebas deben cubrir comportamiento y riesgos concretos. Priorizar recuperación y citas, abstención, cancelación, limpieza de sesiones y recuperación ante fallos. Registrar comandos ejecutados y sus resultados. Las evaluaciones deben indicar corpus, modelo, configuración, hardware y limitaciones.

Los controles visuales y de audio requieren revisión en navegador y hardware apropiado. Una prueba automatizada no acredita aceptación humana. Actualizar aquí los comandos exactos cuando existan herramientas ejecutables.

## Git y entregas

### Revisión de pull requests

Al abrir cualquier PR, incluidas las de mantenimiento sin hito, consultar la lista actual de contribuidores y colaboradores y solicitar revisión en GitHub a todos los humanos elegibles con permisos de revisión. Excluir al autor y a los bots. Comprobar que GitHub registró las solicitudes. Si no hay revisores elegibles o falla una solicitud, registrar el motivo y mantener explícito el estado pendiente.

### Flujo obligatorio al iniciar cada hito

Esta instrucción se aplica a cada milestone que se comience del ROADMAP. El cambio inicial que incorpora este flujo es una contribución de mantenimiento independiente, sin pertenecer a M1 ni a otro hito del producto.

1. Revisar instrucciones, árbol de trabajo, rama base, estado remoto y dependencias del hito. Consultar milestones, issues y pull requests existentes para reutilizarlos y evitar duplicados.
2. Crear o actualizar en GitHub el milestone correspondiente al identificador y título del ROADMAP. Describir resultado, dependencias y criterios de aceptación sin inventar fechas de entrega.
3. Crear issues asociados al milestone con los identificadores de las tareas del ROADMAP, contexto, alcance, entregables, dependencias y verificaciones esperadas. Separar investigación de implementación; registrar decisiones que requieran respuesta del usuario sin asumir su aprobación.
4. Comenzar con la investigación de fundamentos y herramientas exigida por el roadmap. Se pueden utilizar skills y subagentes para investigar, desarrollar o revisar; su trabajo no sustituye la revisión humana de contribuidores.
5. Resolver incrementos en ramas `codex/` y abrir pull requests hacia la rama base; incluir referencias a issues, descripción del resultado, verificaciones ejecutadas y límites. Mantener cambios de mantenimiento ajenos al hito en una PR separada y sin asignarles ese milestone.
6. Vincular cada PR con los issues que resuelve (`Closes #N` cuando corresponda). Conservar abiertos los issues cuya entrega o aceptación siga pendiente; una PR preparada no equivale a un cambio fusionado. No marcar entregables del ROADMAP como integrados en la rama base antes del merge; documentar el avance en las PR y los issues.
7. Cuando todas las entregas del hito estén preparadas y verificadas, publicar un resumen con PR, evidencia y pendientes y comprobar las revisiones de las PR correspondientes; solicitar las que falten y volver a solicitarlas cuando cambios posteriores requieran otra revisión. Esta comprobación final complementa las solicitudes obligatorias de cada PR. Si no hay un revisor independiente con permisos, registrar ese impedimento y pedir que se designe o incorpore uno; no inventar una aprobación ni usar autoaprobación.
8. La solicitud de revisión está autorizada como parte de este flujo. No fusionar PR automáticamente: las revisiones y el merge se realizarán después. Cerrar el milestone solo cuando se hayan integrado los cambios, resuelto los issues obligatorios y registrado la aceptación que requiera el roadmap. Actualizar su estado sin confundir investigado, propuesto, implementado, validado, revisado e integrado.

### Archivos y commits

Conservar `.gitkeep` solo en directorios vacíos. Usar `runtime/` para modelos, índices, cachés, audios y salidas temporales. Revisar con `git check-ignore -v RUTA` si una regla excluye un archivo necesario. Los informes de evaluación seleccionados no se ignoran globalmente.

Excepción acotada por solicitud del usuario: `assets/presentation/` conserva los nueve personajes propios y 20 modelos Piper del perfil de personajes y voces. Sus `.livliv` y `.onnx` usan Git LFS según `.gitattributes`; comprobar hashes y `git lfs fsck` antes de publicar cambios. Mantener sus avisos y metadatos, sin añadir muestras de audio ni ampliar la excepción a otros recursos de `runtime/`. Véase su [guía de preparación y condiciones](assets/presentation/README.md).

Cada vez que se añada contenido versionado real a una carpeta o a sus subcarpetas, eliminar en ese mismo commit los `.gitkeep` que dejan de ser necesarios. Revisar también los directorios antecesores y comprobar el diff preparado antes de abrir una PR. Conservar los placeholders de carpetas que continúen vacías; no crear un archivo de reemplazo solo para justificar su eliminación.

Antes de proponer un commit, revisar el diff y confirmar que no incluye datos privados, artefactos voluminosos o resultados que no puedan justificarse. Los commits, cuando se soliciten, usarán Conventional Commits. No publicar ni desplegar como consecuencia automática de una contribución.

La licencia general del proyecto está pendiente; no copiar una licencia de una dependencia como si cubriera este repositorio.

## Comprobaciones de artefactos M1

Prerrequisitos comprobados: CPython 3.14.9 y uv 0.13.6. Dependencias y lockfile en `tools/artifact-checks/`; no es la instalación del producto. Preparar el entorno puede descargar paquetes públicos de PyPI; las comprobaciones usan después `--offline` y un registro local de esquemas. Ejecutar desde la raíz:

```bash
UV_CACHE_DIR=runtime/cache/uv uv sync --project tools/artifact-checks --locked
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python scripts/check_m1_artifacts.py
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python scripts/check_m1_artifacts.py --check-captures
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python -m unittest tests.unit.test_artifact_checks tests.unit.test_corpus_review tests.unit.test_source_catalog
```

El comando con `--check-captures` requiere las capturas locales referidas en `runtime/sources/`, que no se versionan. Usar `--check-capture DOCUMENT_ID` repetidamente para comprobar solo las capturas disponibles. Un clon sin ellas puede ejecutar la comprobación estructural y de referencias; no debe fingir que comprobó hashes de archivos ausentes. `--contracts-only` limita la ejecución a esquemas/ejemplos técnicos. Los datos `review_pending` no se activan al pasar estas verificaciones.

La revisión manual por versión corresponde al corpus JSON de M1. Consulta la [operación PDF](docs/operations/local-pdf-rag.md) para las cargas del portal y para evaluar el lote experimental.

### Revisión de contenido y catálogo de fuentes

El comprobador M1 verifica además `config/sources.json` y el registro `evaluation/datasets/public/reviews.json`. Un marcador `reviewed` necesita una decisión coincidente con ID, versión y digest; cambiar contenido, URL, vigencia o captura invalida una revisión anterior. No escribir aprobaciones en nombre de personas ni transformar pruebas técnicas en aceptación humana.

```bash
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python scripts/corpus_review.py
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python scripts/check_m1_artifacts.py --require-reviewed
```

El primer comando informa el estado sin modificarlo. El segundo devuelve error si falta revisión; con los documentos pendientes actuales se comprobó ese rechazo esperado. El [procedimiento de revisión](docs/architecture/m1-corpus-review.md) distingue la consistencia del registro de la autenticación de un revisor o la activación del producto.


## Pruebas del prototipo

Para el respaldo Tavily: `UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.unit.test_web_search tests.integration.test_web_fallback`. Usa proveedor simulado y puertos locales; no consume créditos. La [guía de operación](docs/operations/tavily-web-search.md) separa este ensayo de la validación con cuenta real.

Desde la raíz con uv 0.13.6 y CPython 3.14.9:

```bash
uv sync --locked
uv run --locked --offline python -m unittest discover -s tests/unit
uv run --locked --offline python -m unittest discover -s tests/integration
uv run --locked --offline python scripts/check_m1_artifacts.py
```

Las pruebas de navegador usan Playwright Core fijado y Chromium. Con un Chromium ya instalado, señalar su ejecutable mediante `KIOSK_CHROMIUM`. Si no se dispone de uno, instalar Chromium durante preparación con el CLI de Playwright Core. El ensayo se ejecutó con Chromium headless, resolución de 1920 × 1080 y 390 × 844:

```bash
npm ci --prefix tests/e2e --ignore-scripts --no-audit --no-fund
KIOSK_CHROMIUM=/ruta/a/chromium node tests/e2e/kiosk.mjs
KIOSK_CHROMIUM=/ruta/a/chromium node tests/e2e/knowledge_admin.mjs
```

La prueba del kiosco usa un puerto local efímero, evidencia técnica aislada, generación y síntesis simuladas, sin permisos de micrófono. Preparar el reproductor y los personajes propios Jaguar chibi y Jaguar UPV según la [guía local](docs/operations/local-kiosk.md) y definir `KIOSK_EXPECT_AVATAR=1` para exigir carga real del personaje. La prueba usa `assets/presentation/avatars/jaguar-chibi.livliv` y `jaguar-upv.livliv`, sin depender de las muestras de `runtime/avatars/`. Los pantallazos quedan en `runtime/browser/`. La prueba del portal usa un catálogo temporal y el puerto 18767. Si está ocupado, establece `KIOSK_ADMIN_TEST_PORT`.

El ensayo textual con Ollama local y el modelo preparado se ejecuta con `uv run --locked --offline python -m evaluation.run_text_cases`. `--partition reserved` se usa tras congelar prompt y recuperación. El programa informa estado, referencias y texto para revisar fidelidad. Las etiquetas de estado y citas por sí solas no acreditan todos los hechos esperados. Los casos usan artefactos pendientes sin producir un índice operativo.

Para probar conversaciones completas contra el catálogo PDF operativo y Ollama real, inicia Ollama en loopback y ejecuta:

```bash
uv run --locked --offline python -m evaluation.run_kiosk_conversation --root runtime/rag-operational --output runtime/rag-operational/conversation-evaluation.json
```

El ensayo abre un puerto efímero, envía preguntas del conjunto de evaluación y comprueba estado, fragmentos de la respuesta y páginas o URLs esperadas. Usa `--case follow-up` para repetir solo los seguimientos.

Para verificar la regresión del selector de citas de la PR #26, importa en un catálogo de prueba el [Estatuto Orgánico de 2013](https://po.tamaulipas.gob.mx/wp-content/uploads/2013/02/cxxxviii-25-260213F-ANEXO-POLIT%C3%89CNICA.pdf#page=3) con periodo `2013` y vigencia `historical`, y espera a que quede activo. Usa `--cases evaluation/datasets/pdf-rag/kiosk-selector-regressions.json` con el mismo comando y señala el catálogo de prueba mediante `--root`. El caso exige el domicilio social y la cita de la página 3.

El recorrido actual del kiosco usa entrada por texto y salida de voz simulada. Ya no usa `KIOSK_REAL_STT_URL` ni `KIOSK_TEST_AUDIO`; los ensayos históricos de captura no forman parte del alcance vigente. El adaptador STT previo conserva sus pruebas técnicas de backend, separadas de la interfaz.


## Recolección pública de PDFs

Procedimiento y límites en [descarga de PDFs](docs/operations/public-pdf-collection.md).
Biblioteca estándar, sin dependencias nuevas; comprobar los límites de dominio,
selección, firma PDF, deduplicación y reanudación sin red:

```bash
uv run --locked --offline python -m unittest tests.unit.test_public_pdf_collection
python scripts/collect_public_pdfs.py --help
```

En entornos donde la caché global sea de solo lectura, anteponer
`UV_CACHE_DIR=runtime/cache/uv` a los comandos `uv`. La prueba no acredita
contenido, vigencia ni aceptación de los documentos descargados.

### Piloto previo a la comparación de embeddings

Selección, fuentes y límites en el [piloto de PDFs](evaluation/datasets/pdf-pilot/README.md).
Con Python y Poppler preparados, sin dependencias Python nuevas:

```bash
python -m unittest tests.unit.test_pdf_pilot tests.unit.test_public_pdf_collection
python scripts/prepare_pdf_pilot.py --output runtime/pdf-selection/frozen
```

La preparación exige los originales seleccionados con sus hashes exactos; no descarga,
aprueba ni activa contenido. Si ya existe la instantánea, usar otro destino. Los casos
son de desarrollo; el ensayo piloto posterior se describe a continuación y la reserva independiente sigue pendiente.

### Comparador experimental de embeddings

El [protocolo](docs/research/m3-embedding-pilot.md) y el [resultado piloto](evaluation/reports/embedding-pilot-2026-11-23.md) distinguen este ensayo de la ingesta Docling del producto. Con los modelos instalados y Ollama en loopback:

```bash
python -m evaluation.compare_pilot_embeddings prepare --snapshot runtime/pdf-selection/frozen --output runtime/embedding-pilot/common.json
python -m evaluation.compare_pilot_embeddings run --input runtime/embedding-pilot/common.json --output runtime/embedding-pilot/qwen3.json --model qwen3-embedding:0.6b-q8_0 --repetitions 3
python -m evaluation.compare_pilot_embeddings run --input runtime/embedding-pilot/common.json --output runtime/embedding-pilot/bge-m3.json --model bge-m3:567m-fp16 --repetitions 3
python -m unittest tests.unit.test_embedding_pilot tests.unit.test_pdf_pilot tests.unit.test_public_pdf_collection
```

Los comandos no descargan pesos automáticamente, rechazan salidas existentes y generan vectores por modelo separados. Usar otros destinos para repetir. Requieren solo la biblioteca estándar con FTS5; no cambian los runtimes fijados del producto. Las métricas cuentan citas completas, separan tiempos y no evalúan al generador ni su abstención.

Las personalidades se comprueban con las suites unitarias, de integración y el
recorrido del kiosco anteriores. El caso técnico de cuatro personajes verifica
citas intactas, presentaciones habladas e IDs de galería válidos. Véase el
[informe de personalidades](evaluation/reports/character-personalities-2026-11-26.md)
para resultados, límites y la corrección de las pruebas del acceso administrativo.


### Evaluación del corpus completado

La [guía de entrega para embeddings y conversación](docs/operations/embedding-conversation-handoff.md) reúne la preparación del catálogo aislado, los seguimientos #20/#21/#24 y los criterios de entrega. Las pruebas unitarias y de integración anteriores incluyen los planificadores y la procedencia del prototipo. Los informes de campos explícitos y las consultas de desarrollo no sustituyen una comparación del generador o una reserva independiente.
