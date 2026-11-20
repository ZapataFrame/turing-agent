# M1-R2 — Formatos de conocimiento, casos y contratos

> Cambio de alcance del 2026-11-18: la [decisión 0003](../decisions/0003-public-knowledge-corpus.md) exige conocimiento público real. Los ejemplos sintéticos de esta investigación se conservan como antecedentes didácticos, fuera del corpus activo; no autorizan inventar información universitaria. Los conceptos y comparación de formatos siguen siendo referencias para M1.

Fecha: 2026-11-18. Estado: investigación realizada; recomendación y decisión propuestas para revisión en PR. No implementa ingesta, API ni RAG, ni constituye aprobación del alcance. Relacionado con [fundamentos M1-R1](m1-knowledge-foundations.md), [issue M1-R2](https://github.com/ZapataFrame/turing-agent/issues/2) y [decisión propuesta 0002](../decisions/0002-knowledge-formats.md).

## Problema, entradas, salidas y papel en el sistema

Necesitamos editar conocimiento sintético pequeño, identificar sus versiones y preparar casos de evaluación sin perder metadatos. La entrada de esta investigación son las reglas del corpus, categorías aún por concretar y contratos previstos en M1. Su salida es una elección de formatos justificable; no son los documentos finales ni esquemas de API implementados.

El flujo previsto es: autor escribe documento y metadatos → ingesta comprueba estructura y referencias → prepara fragmentos → recuperación entrega evidencia → generación propone respuesta → backend comprueba estructura, citas y acciones. Un formato común facilita comprobar cada frontera sin obligar a usar el mismo lenguaje o framework en todas ellas.

- **Serialización:** representar datos como texto para guardarlos o intercambiarlos.
- **Sintaxis:** comprobar que ese texto puede interpretarse, por ejemplo como JSON.
- **Esquema:** declarar campos, tipos y restricciones; un JSON legible puede incumplirlos.
- **Referencia:** identificar otro documento o fragmento existente. Su existencia requiere una comprobación entre registros adicional al esquema.
- **Contrato de API:** describir mensajes y comportamiento entre cliente y backend; incluye errores y sesión, no solo tipos.
- **Fidelidad semántica:** comprobar que una afirmación se sostiene en la evidencia. Ningún formato o validador estructural la garantiza.

Estos conceptos siguen [RFC 8259 para JSON](https://www.rfc-editor.org/rfc/rfc8259), el [vocabulario de validación JSON Schema 2020-12](https://json-schema.org/draft/2020-12/json-schema-validation) y la descripción de API de [OpenAPI 3.1.2](https://spec.openapis.org/oas/v3.1.2.html). La separación concreta de responsabilidades es una propuesta de este proyecto.

## Alternativas para documentos

| Criterio | JSON: un archivo por documento | Markdown con metadatos separados o cabecera |
| --- | --- | --- |
| Edición de texto | Campos explícitos; saltos y comillas necesitan escape | Cuerpo largo más cómodo; exige convención propia para metadatos |
| Metadatos y tipos | Mismo objeto que el contenido; esquema aplicable directamente | Hay que combinar cuerpo y metadatos y validar ambos |
| Trazabilidad | `document_id` y `version` explícitos, con localización lógica | Identificadores explícitos; hay que definir cómo conservar encabezados/localizaciones |
| Complejidad | Parser disponible en bibliotecas estándar de muchos lenguajes | Extraer metadatos basta si el cuerpo se trata como texto opaco; interpretar/renderizar su estructura requiere un parser Markdown. Si se elige YAML front matter, hace falta su parser. |
| Evolución | Campo de versión del esquema distinto de versión del contenido | Requiere versionar convención de cabecera y su interpretación |
| Adecuación al corpus pequeño | Favorece uniformidad y validación temprana | Favorece documentos extensos de edición humana |

CommonMark 0.31.2 especifica el cuerpo Markdown, pero no el contrato de metadatos que necesita este proyecto. Una cabecera editorial debe documentarse aparte. No se ha evaluado un parser YAML ni incorporado uno. [CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/).

**Recomendación:** JSON UTF-8 por documento para el corpus pequeño. El contenido puede ser texto multilínea, manteniendo metadatos en el mismo objeto. Un corpus oficial futuro con textos largos puede motivar otra decisión y un adaptador de ingesta; no se convierte por ello en requisito previo para avanzar.

## Alternativas para casos

| Criterio | Array JSON | JSON Lines (JSONL) |
| --- | --- | --- |
| Lectura inicial | Un documento con una lista completa | Un objeto JSON por línea |
| Edición manual | Admite formato multilínea legible; comas entre elementos | Cada caso debe ocupar una línea física; los saltos internos se escapan |
| Revisión y procesamiento | Fácil para una colección pequeña; la estrategia de carga depende del lector | Cambios por registro y lectura incremental sencillos |
| Validación | Validar lista y elementos | Validar cada registro y después unicidad y relaciones del conjunto |
| Separación desarrollo/reserva | Archivos o listas separados | Archivos separados, con partición explícita en cada caso |

[JSON Lines](https://jsonlines.org/) requiere UTF-8 y un valor JSON válido por línea; su convención admite terminadores LF y CRLF. Para este proyecto se propone restringir cada valor a un objeto, rechazar líneas vacías y escribir salto final. Son reglas del conjunto de casos, además de las del formato.

**Recomendación:** JSONL en archivos separados para desarrollo y evaluación reservada, con `case_id`, partición, pregunta, categoría, referencias esperadas y comportamiento esperado a concretar en M1-07. Publicar una reserva en el repositorio permite auditarla, pero su validez depende de no usarla para ajustar el sistema; no basta llamarla «reservada».

## Alternativas y complementariedad de contratos

| Opción | Qué resuelve | Límites y papel propuesto |
| --- | --- | --- |
| JSON Schema 2020-12 | Estructura de documento, caso y mensajes: propiedades, tipos, requisitos, enumeraciones y límites | No describe por sí solo rutas HTTP, ni comprueba existencia de referencias o fidelidad. Recomendado como fuente de restricciones estructurales. |
| OpenAPI 3.1.2 | Operaciones HTTP, mensajes, respuestas de error y composición con esquemas | No reemplaza validadores del backend ni una especificación de estados/cancelación. Referencia para describir la API en M1-03/M1-04 y comprobar integración en M2. |
| Tipos/clases específicos del framework | Integración cercana al código y posible generación de documentación | Acoplan el contrato a una elección pendiente de M2. No adoptarlos como única definición durante esta investigación. |

JSON Schema y OpenAPI se complementan. OpenAPI 3.1 permite un Schema Object basado en el dialecto 2020-12; su versión 3.1.2 se usa aquí como referencia explícita, sin afirmar que sea la última ni que cualquier framework la exporte fielmente. Antes de integrar deberán comprobarse dialecto, referencias y errores con las herramientas elegidas. [OpenAPI 3.1.2, Schema Object](https://spec.openapis.org/oas/v3.1.2.html#schema-object), [JSON Schema Core 2020-12](https://json-schema.org/draft/2020-12/json-schema-core).

M1-03/M1-04 definirán los campos exactos y los estados. Se propone resolver `$ref` mediante archivos locales autorizados, sin descargas de esquemas por red durante validación; además de un contrato legible, la implementación deberá configurar explícitamente el mecanismo de resolución.

## Herramientas candidatas y matriz transversal

| Criterio | Biblioteca estándar `json` | `jsonschema` para Python | Ajv para JavaScript/TypeScript |
| --- | --- | --- | --- |
| Función | Parsear/serializar JSON; base del ensayo | Validar JSON Schema, con clase para 2020-12 | Validación de esquemas, con configuración del dialecto correspondiente |
| Calidad verificable | Detecta sintaxis; no aplica un esquema del proyecto | Permite errores por esquema; no acredita fidelidad | Mismo límite estructural; no reemplaza backend |
| Complejidad y dependencias | Ninguna externa al intérprete | Nueva dependencia y transitivas si se adopta | Runtime JS y dependencia si se adopta |
| RAM/VRAM | Sin GPU para parsear; consumo no medido | Sin necesidad conceptual de GPU; consumo no medido | Sin necesidad conceptual de GPU; consumo no medido |
| Español | Ensayo conserva acentos y texto UTF-8 | Datos Unicode; mensajes al visitante requieren adaptación | Datos Unicode; mensajes al visitante requieren adaptación |
| Windows 11 | No probado en esta sesión; debe verificarse en M2 | Compatibilidad efectiva pendiente en runtime elegido | Compatibilidad efectiva pendiente en runtime elegido |
| Operación local | Ensayo sin red | Debe resolver esquemas localmente; no probado aquí | Debe resolver esquemas localmente; no probado aquí |
| Mantenimiento | Unido a versión del intérprete | Dialecto y dependencias deben fijarse | Dialecto, opciones y dependencias deben fijarse |
| Licencia | Python/PSF; no cubre este repositorio | MIT según COPYING consultado | MIT según LICENSE consultado |

Se consultó documentación de [Python 3.14](https://docs.python.org/3.14/library/json.html), [jsonschema, validación](https://python-jsonschema.readthedocs.io/en/stable/validate/) y [Ajv, lenguaje de esquemas](https://ajv.js.org/guide/schema-language.html). La página `stable` de jsonschema mostraba 4.26.0 al consultar; no se ha instalado esa versión. En Ajv se evaluó documentación web, sin fijar release de paquete: debe resolverse si se adopta.

Para los formatos de datos no aplica calidad de voz, GPU ni licencia de modelo. La legibilidad y complejidad de las tablas son valoraciones de diseño; no son mediciones comparativas. No se han medido latencia, memoria ni compatibilidad con Windows. No se propone instalar ambos validadores: elegir uno del lado del backend según M2, y agregar otro solo si una necesidad justifica duplicar validación.

## Experimento reproducible y resultados

Se creó [compare_m1_formats.py](experiments/compare_m1_formats.py), un ensayo aislado con biblioteca estándar de CPython 3.14.9, versión ejecutada en esta sesión. No fija el runtime del producto ni añade un paquete: su selección y manifiestos siguen en M2. No requiere lockfile de dependencias porque no instala ninguna. El código de este ensayo es propio del proyecto; su licencia general sigue pendiente.

Ejecutar desde la raíz del repositorio:

```bash
python docs/research/experiments/compare_m1_formats.py
```

Comando ejecutado el 2026-11-18, con salida:

```text
Runtime: CPython 3.14.9
JSON y Markdown con cabecera JSON: mismo contenido recuperado (1 documento).
Array JSON y JSONL: 2 casos equivalentes; salto en pregunta escapado.
JSON sintáctico acepta documento sin source_type: requiere esquema adicional.
JSON sintáctico acepta referencia inexistente: requiere validación entre registros.
Sin mediciones de rendimiento, validación JSON Schema ni ejecución de RAG.
```

El experimento usa un único documento inventado y dos casos didácticos, además de dos contraejemplos. La variante Markdown usa una cabecera JSON definida exclusivamente para este ensayo, no YAML front matter ni un parser completo de CommonMark. No mide cuál formato es más rápido ni prueba JSON Schema. Demuestra conservación de texto y la diferencia entre sintaxis, estructura requerida y referencias entre registros. No contiene datos finales del corpus ni casos reservados de evaluación.

## Decisión recomendada y pendientes

Proponer en la [decisión 0002](../decisions/0002-knowledge-formats.md): documentos JSON, casos JSONL, restricciones JSON Schema 2020-12 y descripción HTTP posterior con OpenAPI. Conservar comprobaciones de referencias y revisión semántica separadas.

No se incorporan frameworks, servidores, modelos o validadores permanentes. Pendientes: evaluación de esta propuesta en PR, contratos exactos M1-03/M1-04, alcance M1-01, condiciones offline M1-02, corpus/casos M1-05–M1-07, revisión humana M1-08 y pruebas de validadores en el entorno de M2. El ensayo no resuelve ninguno de esos acuerdos.

## Fuentes, versiones y licencias

Consulta de todas las fuentes: 2026-11-18. Se enlazan y resumen; no se copian implementaciones ni ejemplos de terceros.

| Fuente primaria | Versión o condición consultada | Uso y licencia relevante |
| --- | --- | --- |
| [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259) | Estándar JSON, diciembre de 2017 | Base del formato; condiciones de documentos IETF, no una licencia de paquetes. |
| [JSON Lines](https://jsonlines.org/) | Página web sin versión numerada | Convención de registros; ninguna biblioteca copiada o instalada. No atribuir una licencia de software por citar la página. |
| [CommonMark](https://spec.commonmark.org/0.31.2/) | 0.31.2 | Documento bajo CC BY-SA 4.0; referencia al formato, sin copiar su texto o parser. |
| [JSON Schema Core](https://json-schema.org/draft/2020-12/json-schema-core) y [Validation](https://json-schema.org/draft/2020-12/json-schema-validation) | Dialecto 2020-12, publicaciones de junio de 2022 | Condiciones IETF Trust de los documentos; no confundirlas con la licencia del validador. |
| [OpenAPI](https://spec.openapis.org/oas/v3.1.2.html) | 3.1.2, 2025-09-19 | Documento de OpenAPI Initiative/Linux Foundation; verificar licencia del generador elegido por separado. |
| [Python json](https://docs.python.org/3.14/library/json.html) | Documentación 3.14; ejecución local 3.14.9 | Biblioteca estándar; [condiciones Python/PSF](https://docs.python.org/3.14/license.html). |
| [jsonschema](https://python-jsonschema.readthedocs.io/en/stable/validate/) y [COPYING](https://raw.githubusercontent.com/python-jsonschema/jsonschema/main/COPYING) | Documentación stable 4.26.0; licencia de rama main | MIT, conservar avisos si se incorpora; no instalada. Verificar de nuevo el archivo de la versión exacta al adoptar. |
| [Ajv](https://ajv.js.org/guide/schema-language.html) y [LICENSE](https://raw.githubusercontent.com/ajv-validator/ajv/master/LICENSE) | Documentación web y licencia master; sin paquete fijado | MIT, conservar avisos si se incorpora; no instalado. Verificar versión y dependencias al adoptar. |
