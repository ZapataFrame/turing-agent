# M1 — Fuentes ampliadas y registro de revisión

Fecha: 2026-11-20. Estado: entregable en rama/PR; M1 sigue abierto. No existe aplicación, índice RAG ni validación de voz/offline. Las issues #4/#5/#6 cerraron al fusionar PR #14; el roadmap se sincroniza con esa integración real.

## Cambios y motivo

Se completó la lectura original de oferta, aspirantes 2026, LCIA y portada SIISU tras verificar la cadena TLS completa. Antes eran fuentes inaccesibles para este cliente; ahora sus contenidos tienen capturas locales verificadas, sin entrar a cuentas. El conjunto crece de cuatro a ocho documentos y de ocho a once entidades, incluyendo dos contactos docentes institucionales publicados.

El registro de fuentes relaciona URL/publicador con documentos para detectar referencias incorrectas o no catalogadas. El registro de revisión vincula decisión, persona declarada, fecha real, versión y digest del contenido, sin crear aprobaciones. Son comprobaciones locales de artefactos; no autentican personas ni activan el corpus.

Se corrigió el caso de desarrollo sobre programas históricos: ahora requiere enumerar los programas solicitados además del periodo. Se añadieron cuatro casos para las nuevas fuentes. Los cuatro casos reservados no se modificaron para ajustar el sistema. La auditoría técnica de los cuatro documentos heredados se conserva en docs/research/m1-evidence-audit.md.

## Verificaciones ejecutadas

Con CPython 3.14.9, uv 0.13.6 y el lockfile existente:

```bash
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python scripts/check_m1_artifacts.py --check-captures
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python -m unittest discover -s tests/unit -p 'test_*.py'
UV_CACHE_DIR=runtime/cache/uv uv run --project tools/artifact-checks --locked --offline python scripts/corpus_review.py
```

Resultados: nueve esquemas y 31 ejemplos contractuales correctos; ocho documentos, once entidades, dieciséis casos y ocho hashes comprobados; catálogo de ocho fuentes coherente; diecinueve pruebas aprobadas. El registro informa cero aprobados y ocho pendientes. La exigencia `--require-reviewed` devuelve código 1 con «not fully reviewed», rechazo esperado confirmado mediante una comprobación de su código/salida. No se hizo pasar ese resultado por un fallo inesperado ni por autorización de contenido.

Los tests técnicos cubren revisiones ausentes/obsoletas, marcadores sin respaldo, cambios de texto/fuente/captura, duplicados, JSON no válido, datos inmutados y correspondencia del catálogo. No ejecutan modelo, sesiones, audio ni inferencia.

## Límites y siguiente actividad

El proceso publicado de admisión 2026 ya había terminado al consultar: no representa inscripción abierta en noviembre ni una ventana futura. Las páginas de oferta/directorio no declaran actualización; se conserva vigencia desconocida. Los datos públicos de personal no implican horarios o cubículos disponibles.

No se estimaron fechas futuras: sigue faltando una serie comparable suficiente y método revisado. No se obtuvo plano interior ni ubicación exacta del kiosco. El certificado intermedio completado no modifica la confianza global ni constituye reparación permanente del servidor.

Las fuentes y el registro permanecen pendientes de revisión humana. La cola JSON adjunta permite revisar documentos concretos; no contiene decisiones de aceptación. Se solicitará revisión en la nueva PR a los demás colaboradores elegibles y se mantendrán abiertas #7–#10 mientras falte su aceptación/cobertura. La revisión de un subagente no sustituye esa decisión.
