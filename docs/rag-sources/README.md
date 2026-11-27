# Fuentes LaTeX para documentos RAG de la UPV

Esta carpeta agrupa los archivos fuente en LaTeX (`.tex`) y la hoja de estilo común (`upv-rag-doc.sty`) para generar PDFs limpios, con texto seleccionable, páginas numeradas y ficha técnica estandarizada para el sistema RAG del kiosco de la Universidad Politécnica de Victoria (UPV).

## Criterio de veracidad y procedencia

Conforme a `AGENTS.md` y la [decisión 0015](../decisions/0015-prototype-document-corpus.md), los documentos del prototipo pueden combinar fuentes públicas, información aportada por el usuario y contenido elaborado. La revisión evalúa coherencia, cobertura y fidelidad de las respuestas al corpus; no exige que todos los datos sean institucionalmente reales.

Los PDF conservan una presentación limpia sin avisos de demostración ni de recopilación propia. La identidad, versión, hash, origen y adiciones se registran en `document-control.json` y en los manifiestos externos de los lotes. Las fuentes públicas respaldan sus partes correspondientes, no las adiciones. No inventar URLs, firmas o aprobaciones institucionales.

Los 38 archivos `.tex` de esta carpeta son las versiones completadas de los lotes 1–7, consolidadas el 27 de noviembre de 2026. Incluyen tanto el material público como las aportaciones y adiciones del escenario. Los [manifiestos de los lotes](provenance/) y [document-control.json](document-control.json) conservan la procedencia, las versiones y los hashes de las fuentes editables. Los manifiestos se preservan como antecedentes de la generación; sus rutas `base_source` y hashes `base_sha256` corresponden a las ediciones anteriores a esta consolidación.

Se versionan los `.tex`, la plantilla `.sty`, los logotipos, los controles externos y la receta de compilación. Los PDF y sus auxiliares se generan en `runtime/rag-pdfs/`, fuera de Git. Las copias de trabajo de `runtime/completed-batch*/`, la preparación incompleta del lote 6 y las vistas previas obsoletas se eliminaron tras comprobar su consolidación. Se conserva una sola colección final de 38 PDF en `runtime/rag-pdfs/`. Las rutas de origen de los lotes son referencias históricas, no dependencias de compilación. No se activó ningún documento en el catálogo; la integración del corpus mixto requiere verificar explícitamente el flujo de ingesta.

La [verificación de la consolidación](../../evaluation/reports/rag-source-consolidation-2026-11-27.md) registra la compilación de los 38 documentos (177 páginas) y la comparación de su texto con los PDF completados originales.

## Criterios de presentación

- La plantilla reserva espacio para los títulos y el comienzo de su contenido; evita líneas aisladas al inicio o al final de los párrafos.
- Las tablas que continúan en otra página repiten sus columnas e incluyen el título y periodo del documento dentro de la tabla. Los subtítulos de grupo permanecen unidos a su primera fila.
- Las tarifas usan filas alternadas, mayor espacio vertical y columnas de ancho limitado para que los rangos de importes no excedan el margen.
- Los cambios de presentación actualizan la versión y fecha de edición de los documentos; conservan la fecha real de consulta de sus fuentes.
- La compilación y extracción con Poppler permiten revisar texto y paginación. La recuperación de las tablas con Docling debe comprobarse por separado antes de activar una nueva versión en el catálogo.

## Compilación a PDF (en `runtime/rag-pdfs/`)

Los PDFs compilados (con **XeLaTeX + Open Sans**, colores institucionales de la UPV y los logotipos oficiales en `docs/rag-sources/assets/`) se generan en `runtime/rag-pdfs/` (fuera de Git) mediante el script de la skill `.agents/skills/upv-official-rag-docs/`. El script elimina automáticamente los archivos temporales (`.aux`, `.log`, `.out`) y deja únicamente los `.pdf`:

```bash
bash .agents/skills/upv-official-rag-docs/scripts/build_and_verify.sh
```

Para compilar y auditar un archivo específico:

```bash
bash .agents/skills/upv-official-rag-docs/scripts/build_and_verify.sh docs/rag-sources/01-admission-and-new-entry.tex
```

## Estado por lote y cobertura de las 19 categorías

| # | Categoría solicitada | Existente en catálogo local / UPV | Estado LaTeX | Archivo(s) |
| --- | --- | --- | --- | --- |
| 1 | Admisión y nuevo ingreso | PDF oficial 2026 activo + `/aspirantes/` + `/admision-mi/` | **Generado (Lote 1)** | `01-admission-and-new-entry.tex` |
| 2 | Inscripción y reinscripción | PDFs oficiales Sep--Dic 2026 + `/reinscripcion-reactivacion/` | **Generado (Lote 1)** | `02-enrollment-and-reenrollment.tex` |
| 3 | Oferta educativa (1 ficha por carrera) | Páginas oficiales `/im/`, `/itiid/`, `/ingenieria-en-tecnologias-de-manufactura/`, `/ingenieria-en-sistemas-automotrices/`, `/la/`, `/lcia/`, `/maestria-en-ingenieria/`, `/dcta/` | **Generado (Lote 2 — 8 fichas)** | `03a-program-mechatronics-engineering.tex` … `03h-program-doctorate-advanced-sciences.tex` |
| 4 | Planes de estudio y temarios (1 por carrera y versión) | **370 PDFs oficiales descargados** en `runtime/study-plans/` (6 mapas curriculares 2024 + 331 temarios vigentes 2024 + 31 históricos + 2 DCTA) | **Generado (Lote 5: 6 planes + Lote 6: 6 temarios condensados 2024)** | `04a-study-plan-…` … `04f-study-plan-…` y `04a-syllabi-…` … `04f-syllabi-…` |
| 5 | Calendario escolar | PDF gráfico 2026--2027 en catálogo local (`needs_layout` resuelto mediante transcripción visual) | **Generado (Lote 1)** | `05-academic-calendar-2026-2027.tex` |
| 6 | Costos y formas de pago | Página oficial `/tarifas/` (aprobadas 27-nov-2025) + avisos 2026 | **Generado (Lote 1)** | `06-tuition-fees-and-payments.tex` |
| 7 | Directorio de atención | `UPV-DIRECTORIO.pdf`, `Organigrama_.pdf`, contactos 2025--2026 y titulares 2026 | **Generado (Lote 3)** | `07-contact-directory.tex` |
| 8 | Trámites escolares | Tarifas 2025--2026 + reactivación, IMSS, seguro escolar y TOEFL | **Generado (Lote 3)** | `08-academic-procedures.tex` |
| 9 | Credencial estudiantil | Reglamento de Alumnos (Arts. 5 y 6) + tarifa oficial (\$180) | **Generado (Lote 3)** | `09-student-id-card.tex` |
| 10 | Transporte escolar: acceso | `/transporte/`, PDF inducción sep 2025 (Transpais, \$31 viaje / \$310 paquete 2 semanas) | **Generado (Lote 3)** | `10-school-transport-access.tex` |
| 11 | Transporte: rutas, paradas y horarios | PDF oficial sep 2025 (Ruta 01 Libertad y Ruta 02 Tamatán completas) | **Generado (Lote 3)** | `11-school-transport-routes-and-schedules.tex` |
| 12 | Becas y apoyos | Lineamientos 2026 (30\%, 50\%, 100\%) + continuidad TSU + movilidad | **Generado (Lote 3)** | `12-scholarships-and-financial-aid.tex` |
| 13 | Reglamento y reglas académicas | PDF `UPV-II-REGLAMENTO-DE-ALUMNOS-26082015.pdf` activo + `/reglamentos_/` + reglas 2026 | **Generado (Lote 1)** | `13-student-regulations-and-academic-rules.tex` |
| 14 | Estancias, estadías y servicio social | `/vinculacion/`, organigrama y planes publicados (sin guía pública de servicio social) | **Generado (Lote 4)** | `14-internships-and-professional-practice.tex` |
| 15 | Titulación y egreso | Continuidad TSU--Licenciatura 2026 + cédula electrónica + tarifas de egreso | **Generado (Lote 4)** | `15-graduation-and-degree-process.tex` |
| 16 | SIISU y Eclass | Portadas públicas verificadas + `01-Lineamientos-de-Eclass.pdf` + `Manual_de_usuario.pdf` (Meeting) + SIITA | **Generado (Lote 4)** | `16-siisu-and-eclass-platforms.tex` |
| 17 | Biblioteca y otros servicios del campus | `/unidad-salud/` (Enfermería y Psicopedagogía), `/tutorias/`, tarifas biblioteca/lockers, reglamentos | **Generado (Lote 4)** | `17-campus-services-and-student-health.tex` |
| 18 | Ubicación y orientación del campus | Dirección oficial verificada (SIC + convocatorias + TECNOTAM + Edificio A Psicopedagogía) | **Generado (Lote 4)** | `18-campus-location-and-orientation.tex` |
| 19 | Actividades y oportunidades | `/vidaestudiantil/`, `/toefl/`, `/movilidad-academica/`, `/dme/`, `/vinculacion/`, `/bolsa-de-trabajo/` | **Generado (Lote 4, act. v1.1)** | `19-student-activities-and-opportunities.tex` |
| 20 | Identidad institucional, calidad, privacidad, ética y transparencia | `/calidad/`, `/privacidad/`, `/comite-de-etica/`, `/transparencia/`, `/contraloria-social/`, `/himno-de-las-universidades-politecncias/` | **Generado (Lote 7)** | `20-institutional-identity-and-governance.tex` |
