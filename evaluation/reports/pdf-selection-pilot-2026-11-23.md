# Selección inicial de PDFs para comparar embeddings

Fecha local: 2026-11-23, America/Monterrey. Rama `codex/pdf-selection-review`; entrega local sin commit ni publicación. Relacionado con M1-05/M1-07 y el futuro ensayo M3-R2/M3-06. No cierra esos hitos ni sus revisiones humanas.

## Resultado

Se recuperaron 6,331 registros distintos en 64 páginas de la API pública UPV. El filtro existente produjo 219 candidatos, 14 exclusiones por indicadores personales y 6,098 registros no priorizados. Es clasificación de metadatos, no inspección del contenido completo. El inventario y la cola están fuera de Git.

Se inspeccionaron ocho candidatos: cuatro para el banco inicial, dos calendarios pendientes de conservar semántica visual, un escaneo pendiente de OCR y un horario descartado. Los siete originales conservados suman 2,068,811 bytes. El original, texto y miniatura del horario se eliminaron; se conserva solo su ficha de exclusión con procedencia y hash.

El [dataset](../datasets/pdf-pilot/README.md) incluye 12 positivos de desarrollo y cuatro controles. Se leyeron y renderizaron las páginas que respaldan respuestas: primera página de los cuatro seleccionados y segunda página de convocatoria 2025 y reglamento. También se inspeccionaron las páginas de los tres calendarios pendientes. Se contrastó texto, institución y periodo; no se ratificó vigencia actual. No se registraron aprobaciones humanas ni se activaron documentos.

## Verificación ejecutada

Con Python 3.14.8 del equipo y Poppler 26.08.0, sin nuevas dependencias:

```bash
python -m unittest tests.unit.test_pdf_pilot tests.unit.test_public_pdf_collection
python scripts/collect_public_pdfs.py --reuse-catalog --output runtime/pdf-selection --ids 45347,42883,40798,39771 --include '.*' --max-pdfs 4
python scripts/prepare_pdf_pilot.py --output runtime/pdf-selection/frozen
git diff --check
```

Pasaron nueve pruebas focalizadas: límites de descarga y selección, evidencia en página correcta, IDs ausentes/duplicados, originales alterados, rutas externas, casos inválidos y rechazo a sobrescribir instantáneas. La selección explícita reutilizó cuatro originales sin descargas adicionales. La preparación verificó cuatro hashes, 18 páginas y las citas de los 12 positivos; se repitió en `runtime/pdf-selection/frozen-verification`. La instantánea local conserva fuentes, casos y hashes de páginas; no es un índice vectorial. `git diff --check` no informó errores. No se ejecutaron API, navegador, Docling, OCR, embeddings ni ensayos del kiosco.

La cadena TLS de UPV volvió a omitir Sectigo R36. Se obtuvo el emisor desde la URL AIA por HTTP tras fallar HTTPS, y OpenSSL verificó emisor y certificado de servidor hasta las raíces del sistema. Las páginas y PDFs se consultaron por HTTPS verificado, sin modificar la confianza global ni usar modo inseguro. El PEM y el diagnóstico permanecen locales.

## Límites y continuidad

El horario descartado demuestra que un título pertinente puede ocultar contenido que no sirve al kiosco. Los calendarios demuestran que disponer de texto no garantiza conservar sus relaciones visuales. Antes de comparar embeddings se deben congelar fragmentos comunes y revisar evidencia completa. No hay aquí elección de modelo, migración de base de datos ni aceptación del corpus. Los casos de desarrollo no deben presentarse como una reserva independiente.
