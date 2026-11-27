---
name: upv-official-rag-docs
description: >-
  Generate, redesign, compile, and verify official-style UPV institutional PDF documents
  in LaTeX (XeLaTeX + Open Sans) optimized for the local RAG catalog. Use this skill whenever
  creating, updating, or auditing `.tex` documents under `docs/rag-sources/` or preparing
  clean PDFs for the UPV kiosk RAG system.
---

# Generación de documentos institucionales UPV para RAG

Esta skill estandariza la identidad visual oficial de la Universidad Politécnica de Victoria (UPV), la redacción limpia para recuperación híbrida (Docling + embeddings + Ollama) y las reglas de veracidad.

## Reglas obligatorias antes de redactar

1. **Alcance y procedencia (`AGENTS.md` y Decisión 0015):**
   - En el prototipo se admite contenido público, aportado por el usuario y elaborado para completar el escenario. Revisar coherencia con los demás documentos y conservar origen y adiciones en el manifiesto externo.
   - Reservar `official_public` para originales institucionales públicos; clasificar documentos mixtos o elaborados según su origen, como `synthetic_demo`. No exigir avisos de demostración dentro del PDF.
   - No inventar URLs, firmas, autorizaciones ni contactos atribuidos a personas reales. Las referencias públicas no respaldan las adiciones que no contienen.
2. **PDFs 100% limpios para el bot (cero ruido):**
   - **Nunca** escribir recuadros de pendientes, avisos de «no localizado», jerga técnica (`sistema RAG`, `Docling`, `WordPress`, `timeout`, `SHA-256`) dentro del `.tex` que se compila a PDF. Conservar referencias a otros periodos necesarias para delimitar la vigencia.
   - Si un dato sigue sin resolverse en el escenario del prototipo, omitirlo del PDF y registrarlo en [`docs/rag-sources/missing-info-tracker.md`](../../../docs/rag-sources/missing-info-tracker.md) y en la respuesta al usuario.
   - Si el documento lista carreras de la oferta educativa, colocar cada carrera en su propia línea comenzando con `Ingeniería ...` o `Licenciatura ...` para compatibilidad con `offer_programs()` en el backend.
   - Toda fecha debe escribirse completa (día, mes y año; y día de la semana en calendarios).

## Identidad visual institucional UPV (NO colores del Gobierno de Tamaulipas)

Todo archivo `.tex` en `docs/rag-sources/` debe usar:

- **Clase y paquete:** `\documentclass[10pt,letterpaper]{article}` y `\usepackage{upv-rag-doc}`.
- **Motor:** `xelatex` (obligatorio para usar `Open Sans` y `Liberation Mono` con UTF-8 nativo).
- **Paleta institucional oficial UPV (extraída de los logotipos oficiales):**
  - Morado institucional UPV: `#6B0C70` (`upvprimary`) y morado profundo `#4B084F` (`upvprimarydark`).
  - Verde institucional UTyP / BIS: `#188877` (`upvteal`).
  - Arena/dorado del logotipo UPV: `#C59B6B` (`upvaccent`).
  - Lavanda suave para tablas y acentos: `#F6F0F7` (`upvtint`).
  - Tinta carbón `#22252A` (`upvink`) y gris institucional UPV `#696B6D` (`upvmuted`).
  - **No usar** colores guinda/vino del Gobierno de Tamaulipas ni su membrete.
- **Logotipos oficiales integrados en página 1 (`\upvMakeTitle`):**
  - Izquierda: `docs/rag-sources/assets/logo-upv-bis.png` (UPV | BIS Universities).
  - Derecha: `docs/rag-sources/assets/logo-utyp.png` (UTyP).
  - Comprobar con la extracción real cómo Docling trata los logotipos; el diseño no acredita su clasificación como `picture`.
- **Tablas ejecutivas:** cabecera `\rowcolor{upvprimary}` con celdas `\thcell{...}`, filas alternadas `\rowcolor{upvtint}` (o subgrupos `\upvSubHead{N}{...} \\*` para evitar encabezados huérfanos) y cierre `\arrayrulecolor{upvaccent}\bottomrule`.
- **Pie institucional y paginación:** dirección, teléfono, sitio institucional y `Página X de Y`; sin versiones ni referencias al kiosco.
- **Cierre público:** `\upvMakeMetadata` muestra fecha de actualización y periodo; las referencias públicas van en `upvSources`. No repetir el título ni mostrar una ficha de auditoría.

## Redacción y control editorial

- Usar títulos directos: «Programas de asignatura», «Trámites escolares», «Servicios del campus». Evitar «Ficha 1», «Temario condensado» y calificativos de auditoría como «confirmado» o «verificado» en títulos y etiquetas. Conservar esos términos cuando tengan significado sustantivo en una norma o procedimiento.
- No incluir referencias al equipo del kiosco, notas de recopilación propia ni estados de revisión en el PDF. Conservar autoría real, versión, consulta, procedencia y revisión pendiente en `docs/rag-sources/document-control.json`; actualizar la entrada al editar el documento.
- El estilo institucional no acredita emisión o aprobación por la UPV. No inventar áreas elaboradoras, firmas, sellos, folios o autorizaciones. Identificar un área responsable solo con respaldo verificable. Retirar un estado visible de borrador no cambia el estado interno de revisión.
- Conservar los hechos respaldados y sus condiciones de vigencia al simplificar la presentación.
- Mantener títulos unidos al contenido con `needspace` y separadores nativos `\titlerule`. Unir subtítulos de tabla a la primera fila (`\*`); repetir columnas y contexto con `\upvTableContinuation{N}`. Revisar el salto entre un cuatrimestre y su primera asignatura.

## Plantilla mínima de un documento `.tex`

```latex
\documentclass[10pt,letterpaper]{article}
\usepackage{upv-rag-doc}

\renewcommand{\upvDocCategory}{CATEGORÍA INSTITUCIONAL}
\renewcommand{\upvDocTitle}{Título claro del documento}
\renewcommand{\upvDocVersion}{1.0.0}
\renewcommand{\upvDocUpdated}{26 de noviembre de 2026}
\renewcommand{\upvDocCycle}{Ciclo o periodo aplicable}
\renewcommand{\upvDocConsultDate}{26 de noviembre de 2026}

\begin{document}
\upvMakeTitle

\section{Primera sección}
Contenido verificado, claro y auto-contenido.

\upvMakeMetadata

\subsection*{Fuentes oficiales consultadas}
\begin{upvSources}
  \item UPV. \emph{Nombre del documento o página}. \url{https://www.upvictoria.edu.mx/...}
\end{upvSources}

\end{document}
```

## Flujo paso a paso al generar o actualizar documentos

1. Consultar fuentes locales (`runtime/pdf-selection/catalog.json`, `runtime/rag-operational/`, `runtime/rag-prep/`) y, si hace falta, páginas/PDFs públicos oficiales de `upvictoria.edu.mx` respetando TLS verificado (`runtime/pdf-selection/issuer.pem`) y pausas de 1 s sin autenticación.
2. Redactar o actualizar el `.tex` en `docs/rag-sources/<NN>-<slug-in-english>.tex` siguiendo las reglas anteriores.
3. Actualizar el control interno en `docs/rag-sources/document-control.json` sin atribuir aprobación institucional. Registrar los faltantes reales y hashes SHA-256 de respaldo en `docs/rag-sources/missing-info-tracker.md` y actualizar el índice en `docs/rag-sources/README.md`.
4. Compilar, auditar y limpiar archivos temporales con el script de esta skill (deja **únicamente `.pdf`** en `runtime/rag-pdfs/`, sin `.aux`, `.log` ni `.out`):
   ```bash
   bash .agents/skills/upv-official-rag-docs/scripts/build_and_verify.sh docs/rag-sources/<archivo>.tex
   ```
   (Sin argumentos compila y audita todos los `docs/rag-sources/[0-9]*.tex`.)
5. Inspeccionar visualmente al menos la página 1 (y una página con tabla si aplica) convirtiendo a PNG con `pdftoppm -png -r 150` en `runtime/rag-prep/` antes de dar el lote por terminado.
