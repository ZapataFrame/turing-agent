# Reporte de proyecto

Avance técnico del kiosco conversacional UPV, versión 0.7, 1 de diciembre de
2026. Base de código: `main`, commit `a831fb2`; rama documental
`codex/project-report`. Todo el contenido editable está en esta carpeta.

## Organización

- `main.tex`: datos de portada y orden del documento.
- `style.tex`, `cover.tex`, `assets/`: presentación y logotipos.
- `sections/`: resumen, introducción, generalidades, problema, fundamentos,
  metodología, diseño, resultados y conclusiones.
- `figures/`: diagramas vectoriales editables en TikZ.
- `evidence/`: trazabilidad del avance y guía de evidencias.
- `build.sh`: compilación local con XeLaTeX.

La presentación utiliza Manrope, la familia del portal, a 11 puntos, carta,
interlineado 1.18 y los logotipos del reporte proporcionado en Descargas/Reporte.
La organización temática toma como referencia la tesina indicada por el usuario,
adaptada al proyecto actual. No se copian su contenido empresarial, documentos
digitalizados, expedientes administrativos, bibliografía ni datos de asesores.

## Contenido y evidencia

El documento describe el código disponible en el commit de base. Distingue
implementación, preparación del corpus, resultados históricos y verificaciones
nuevas. No presenta Groq ni los experimentos descartados como parte del sistema.
Las referencias del RAG se explican como función del software; no se incorporan
citas bibliográficas externas al reporte.

La verificación del corte anterior `47757fd` registró 125 pruebas unitarias (124 aprobadas y una omitida),
28 de integración aprobadas y artefactos M1 correctos. Logs locales en
`runtime/project-report/verification-main/`. El detalle de sustento está en
`evidence/technical-basis.md`. No se ejecutaron modelos reales para esta revisión.

## Compilación

Requiere XeLaTeX y los paquetes declarados en `style.tex`, incluidos Babel español,
fontspec, TikZ, listings, longtable y amsmath. Desde la raíz:

```bash
bash docs/project-report/build.sh
```

Salida: `docs/project-report/project-report.pdf`, junto a `build.sh`. Los auxiliares
y registros de compilación permanecen en `runtime/project-report/`,
fuera de Git. El script deshabilita shell escape y hace tres pasadas para resolver
índice y referencias internas. Revisar el PDF después de editar contenido.

El alcance de esta entrega se limita a la carpeta documental. La compilación
no acredita aceptación del producto.

## Edición de lectura simplificada

La versión 0.7 reduce repeticiones, fórmulas y detalles operativos en el cuerpo.
Conserva objetivos, funcionamiento RAG, algoritmos, modelos, resultados y límites.
Los registros técnicos se mantienen en `evidence/`. Esta edición no añade ensayos
del producto: se verifica la compilación y presentación del reporte.

La versión 0.7 omite referencias a Git, rutas y organización del repositorio en
el PDF. El sustento interno permanece en `evidence/`; los cinco nombres se
presentan como integrantes, sin asignar contribuciones individuales.

Las fuentes Manrope regular y negrita se incluyen en `assets/fonts/`, con su
licencia OFL. Se derivan del archivo variable WOFF2 del portal (pesos 400/700).
La consulta web se describe por su función, sin clasificar su activación.

La maquetación utiliza secciones continuas, títulos con acento institucional,
encabezados de logotipos reducidos y pies de figura uniformes. La portada
jerarquiza el título y el equipo; las capturas se mantienen junto a sus pies.

Los detalles visuales usan una paleta morada discreta: números de sección sobre
fondo lavanda, cabeceras de tabla suaves y pies de figura con jerarquía de color.
La portada incorpora una franja lateral y un motivo geométrico vectorial.
