# M1 — Herramientas para comprobar contratos y corpus

Fecha: 2026-11-20. Estado: selección de herramientas para artefactos, sin elegir framework/backend ni validar el producto. Complementa la comparación M1-R2 y la decisión 0002.

## Problema y funcionamiento

Un archivo JSON puede parsearse y seguir incumpliendo el contrato, y una referencia válida por formato puede apuntar a un documento inexistente. La comprobación requiere tres pasos: interpretar JSON estrictamente, validar la estructura con un esquema y comprobar relaciones del conjunto. La fidelidad a fuentes y el comportamiento real de cancelación requieren revisión y pruebas de producto adicionales.

Entrada: esquemas 2020-12, ejemplos técnicos positivos/negativos y documentos públicos seleccionados. Salida: diagnóstico reproducible por archivo/caso, sin inferencia ni acceso a cuentas. Las capturas de fuentes se almacenan en runtime; los esquemas solo se resuelven desde un registro local de URN, sin descargas implícitas.

## Comparación y decisión

| Alternativa | Ventaja | Límite | Elección |
| --- | --- | --- | --- |
| Biblioteca estándar json | Sin dependencia externa, lectura reproducible | No implementa JSON Schema ni validación de formatos URI/fecha | Se usa para lectura, no como único validador. |
| jsonschema + referencing | Reutiliza esquemas 2020-12 y registro local; diagnósticos por campo | Añade dependencias y necesita activar comprobadores de formato | Elegida para herramientas de artefactos. |
| Ajv + runtime JavaScript | Adecuado para esquema compartido con una interfaz JS | Añadiría otro runtime de herramientas antes de elegir el frontend | Se conserva como alternativa, sin instalarla. |

La comparación de formatos/lenguajes y licencias permanece en [M1-R2](m1-formats-and-contracts.md). Para esta comprobación concreta se fijan jsonschema 4.26.0 y referencing 0.37.0; el extra format-nongpl aporta comprobadores de URI/fecha que no están en la instalación mínima inspeccionada. No basta escribir `format` en el esquema si el validador no lo aplica.

Las herramientas se aíslan en tools/artifact-checks: Python 3.14.9 de la máquina de trabajo, pyproject y uv.lock. Esto no selecciona el runtime del backend, que sigue en M2. Dependencias directas y transitivas quedan fijadas en el lockfile. La instalación prepara el entorno y puede requerir Internet; las comprobaciones posteriores usan ese entorno y no consultan servicios externos.

No se mide calidad de voz ni VRAM: no aplica GPU a este validador. RAM y tiempos no se han comparado, español se conserva como UTF-8 y el entorno Windows objetivo sigue sin comprobar. La elección se apoya en cubrir errores estructurales y mantener una sola herramienta de validación; no promete mayor rendimiento que Ajv.

## Fuentes y licencias

Consultadas el 2026-11-20: [jsonschema, validación y FormatChecker](https://python-jsonschema.readthedocs.io/en/stable/validate/), [referencing, registro y recursos](https://referencing.readthedocs.io/en/stable/intro/), [uv, estructura y lockfile](https://docs.astral.sh/uv/concepts/projects/layout/). Son documentación primaria y no prueba de que el backend exista.

jsonschema declara MIT en su [COPYING](https://raw.githubusercontent.com/python-jsonschema/jsonschema/main/COPYING); no transfiere esa licencia al repositorio. Revisar el inventario de distribuciones fijadas al distribuir las herramientas. No se incorporan pesos, voces ni personajes mediante esta selección.

Los comandos comprobados y resultados reales se registrarán en CONTRIBUTING y en el informe de la entrega. No declarar pruebas de API, recuperación, privacidad efectiva de sesiones o audio por validar solo mensajes de ejemplo.
