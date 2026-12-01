# Mejoras locales de conversación y presentación

Fecha: 2026-11-30. Estado: implementado y validado técnicamente en Linux local; revisión humana de estilo, voz e instalación definitiva pendiente. Incremento preparado para revisión en una rama de publicación.

## Resultado

- Las intervenciones sociales completas, identidad y capacidades responden sin consultar RAG. Las preguntas mixtas conservan la recuperación. Se probó también ausencia de catálogo.
- Las respuestas factuales conservan sus hechos y citas. Ollama elige un plan cerrado de apertura, disposición y cierre; se reutiliza únicamente ese plan por personaje y estructura, sin almacenar preguntas ni respuestas en la caché.
- Selección limitada a 35 s; composición limitada a 12 s y al margen restante de la solicitud. Cancelación propagada. Si falla el motor, solo puede usarse un extracto con cobertura estricta; de otro modo se informa el fallo de interpretación, sin afirmar ausencia documental por ese motivo.
- Las citas incluyen `document_url` para abrir el PDF local y su página. La procedencia se conserva como `source_url`. Una versión retirada deja de ser accesible por el endpoint público.
- Las nueve miniaturas servidas son de 768 × 1152, con encuadre superior en tarjetas 4:3. Se corrigieron paginación, espaciado y descarga del panel administrativo.
- Pulsar el personaje habilita seguimiento del puntero dentro del escenario; salir restaura reposo y se respeta movimiento reducido.
- Se renombraron los nueve paquetes propios; Jaguar chibi es principal y hay ocho alternativas, con cuatro personajes destacados y sus voces asociadas. Los ocho paquetes de muestra se eliminaron de `runtime/avatars/` y sus opciones se retiraron de los perfiles operativos.
- Se integraron reconstrucciones ImageGen solo en las regiones de la marca de cuerpo y portada; se retiró su capa adicional de presentación. El registro externo `assets/presentation/avatars/visual-edits.json` conserva procedencia, hashes, regiones y metadatos originales. Rig, anclajes, transparencia y otras texturas se verificaron contra los originales respaldados localmente.

## Verificación

Comandos ejecutados desde la raíz, con los entornos preparados:

```bash
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest discover -s tests/unit
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest discover -s tests/integration
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python scripts/check_m1_artifacts.py
KIOSK_CHROMIUM=/usr/bin/brave KIOSK_EXPECT_AVATAR=1 node tests/e2e/kiosk.mjs
KIOSK_CHROMIUM=/usr/bin/brave node tests/e2e/knowledge_admin.mjs
```

Resultados: 145 pruebas unitarias ejecutadas, una omitida, sin fallos; 30 de integración aprobadas; comprobador M1 correcto sin aprobar revisiones humanas. Ambos recorridos e2e finalizaron correctamente, incluyendo personajes propios reales, escritorio 1920 × 1080 y móvil 390 × 844. Se revisaron además el modal propio y los controles administrativos en el navegador integrado.

Validación de assets: nueve hashes de paquete coincidentes, ZIP íntegros, rig/anclajes y texturas ajenas a la edición sin cambios, alfa idéntica en el cuerpo y ningún píxel cambiado fuera de las regiones declaradas. Los nueve previews activos tienen 768 píxeles de ancho. La API activa conserva evidencia, avatar y voz disponibles; el endpoint documental devuelve PDF real.

## Ensayos con motor local y límites

Los saludos técnicos se resolvieron sin citas en 6–10 ms en el primer ensayo. Una petición mínima real a Phi-4 Mini necesitó 8.21 s, lo que mostró que el límite inicial de composición de 3 s era insuficiente en este equipo. La composición medida tras acortar el prompt y ajustar presupuesto produjo un plan válido en 9.43 s; las siguientes del mismo tipo pueden reutilizarlo. Son mediciones locales, sin TTS, no garantías de latencia.

La consulta «Explícame la misión de la UPV» detectó dos fallos durante el desarrollo: presupuesto demasiado corto y selección de encabezados o del himno en lugar de la declaración. Se corrigió la lectura de misión/visión institucional explícita con una regresión de contenido y fuentes distintas. El ensayo final recuperó la declaración completa y su página en 0.021 s, antes de composición y voz.

Los registros técnicos viven en `runtime/kiosk-improvements-*.log/json`, `runtime/kiosk-mission-final.json` y `runtime/ui-*-e2e.log`; no son conversaciones de visitantes. Las pruebas con motores simulados y las realizadas con Ollama se mantienen diferenciadas. La generación es controlada, sin paráfrasis factual libre; otras preguntas abiertas aún dependen del rendimiento y selección del modelo local. No se garantiza que ningún fallo de hardware pueda producir una espera o indisponibilidad.

## Operación y reversión

Arranque diario: `./start-kiosk.sh`. El perfil activo conserva el catálogo de 38 documentos en `runtime/rag-prototype-local/`. Las configuraciones y los nueve originales previos a la edición se respaldaron en `runtime/backups/avatar-config-*` y `runtime/backups/avatar-originals-*`. Los paquetes de muestra solo se vuelven a descargar mediante preparación explícita de un perfil separado.
