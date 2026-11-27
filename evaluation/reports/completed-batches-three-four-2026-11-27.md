# Lotes 3 y 4 para pruebas privadas

Colección: `runtime/completed-batches-three-four/`. Incluye copias de los doce documentos 07, 08, 09, 10, 11, 12, 14, 15, 16, 17, 18 y 19. Se conserva el formato de los lotes anteriores, sin etiqueta visible en los PDF y con clasificación `synthetic_demo`, procedencia de campos y exclusiones en `manifest.json`. Las referencias documentales de contexto no respaldan las ampliaciones generadas. El catálogo operativo no se activa ni modifica.

## Alcance

- Directorio: ubicaciones, horarios y canales de atención por área; sin inventar correos personales o extensiones telefónicas.
- Trámites: expedientes, plazos y entrega; bajas y cambio de carrera coherentes con el calendario del lote 1.
- Credencial: requisitos diferenciados, fotografía, cinco días hábiles de expedición, notificación, vigencia y corrección.
- Transporte: Libertad, Tamatán y Mixta; exclusivamente matutino de ida al campus, sin regreso ni corridas vespertinas. Se conserva el material base de Libertad/Tamatán y se genera el recorrido de Mixta como parte del escenario. Venta, registro, reglas, operación y reportes completados.
- Becas: renovación, compatibilidad, cancelación, orientación y tres bachilleratos sintéticos de convenio. No se garantiza elegibilidad para apoyos externos reales.
- Prácticas: registro, asesores, formatos solicitados al área, evaluación, estancias y estadías; servicio social de 480 horas con proceso independiente.
- Titulación: modalidades, expediente, inglés, revisión y entrega; contacto por canales del material base.
- Plataformas: pasos de consulta, recuperación de acceso y soporte, sin acceder a ninguna cuenta.
- Servicios: Biblioteca, préstamos, reservas, cafetería, cómputo, laboratorios y ubicación de Enfermería.
- Orientación: esquema de edificios sin escala, accesibilidad, visitantes y ubicación del kiosco solo dentro del escenario.
- Actividades: inscripción, horarios, cupos, certificaciones, movilidad y atención de Bolsa de Trabajo, sin afirmar disponibilidad de vacantes históricas.

## Construcción

Comando: `python3 runtime/completed-batches-three-four/build.py`. Dos pasadas XeLaTeX por documento; auditoría de texto, Open Sans, paginación y desbordamientos mayores de 10 pt. Hashes y resultados en `build-audit.json`. PDF en `pdfs/`, fuentes en `sources/` y páginas de revisión a 150 dpi en `review/`. El ZIP contiene doce PDF y el manifiesto externo. Las fuentes públicas originales se conservan; no se ejecutan ingesta, embeddings ni recuperación con motores reales.

Resultado: doce compilaciones `OK`, 38 páginas, con Open Sans, paginación coincidente y sin desbordamientos horizontales mayores de 10 pt. Se renderizaron las páginas a 150 dpi y se inspeccionaron las doce primeras y últimas páginas, más los nuevos bloques de Mixta, el esquema, trámites y actividades. Se revisó también la referencia de transporte en orientación para que enumere las tres rutas y excluya regreso y corridas vespertinas. El ZIP se comprobó íntegro con doce PDF y manifiesto. `git diff --check` pasó.


## Limpieza posterior del 27 de noviembre de 2026

Las rutas de los lotes en `runtime/` descritas arriba son históricas: sus copias duplicadas se eliminaron después de consolidar los 38 LaTeX en `docs/rag-sources/`. Los manifiestos y auditorías de los lotes completados se conservan en `docs/rag-sources/provenance/`. La compilación vigente se realiza desde esa carpeta de fuentes; los PDF finales están en `runtime/rag-pdfs/`.
