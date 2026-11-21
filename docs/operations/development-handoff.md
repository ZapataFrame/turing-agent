# Retomar el kiosco UPV

El prototipo vive en `agent/autonomous-development`. Usa `git status --short --branch` y `git log -5 --oneline` para ubicar el último hito. Guarda los cambios verificados en commits locales.

## Dónde tocar

- `apps/kiosk/index.html` y `kiosk.css` definen el orden de consulta, respuesta y personalización. El formulario va primero. El panel del asistente muestra la selección actual y abre los ajustes con un `details` nativo. [Sistema visual](../../DESIGN.md)
- `apps/kiosk/kiosk.js` controla la sesión, el foco y los estados del micrófono y del audio. `holds(work)` protege frente a resultados tardíos. **Nueva consulta** borra el historial y conserva la presentación elegida para la visita. **Terminar sesión** y la inactividad restablecen los ajustes.
- `apps/kiosk/avatar.js` encapsula LivLiv. `apps/backend/server.py` sirve la interfaz y la API. La procedencia y vigencia de cada cita vienen del backend. [Contratos](../architecture/contracts/README.md)
- `evaluation/datasets/public/` contiene el corpus. `--preview-corpus` habilita la demostración local con el aviso de revisión pendiente. El perfil normal exige el índice construido con fuentes revisadas. [Revisión de fuentes](../architecture/m1-corpus-review.md)

## Verificar y continuar

Desde la raíz, con las dependencias de Python y del navegador instaladas, ejecuta `node tests/e2e/kiosk.mjs`. Usa `KIOSK_CHROMIUM` si Chromium está en una ruta específica. La prueba arranca su propio servidor y cubre consulta, fuentes, cancelación, voz y navegación por teclado. Con LivLiv preparado, `KIOSK_EXPECT_AVATAR=1` exige cargar el personaje. [Dependencias y pruebas](../../CONTRIBUTING.md#pruebas-del-prototipo)

La configuración de demostración usa `runtime/kiosk-preview.json` y el puerto 8766. Consulta `/api/health` para revisar evidencia, voz y catálogo. Los modelos y los recursos descargados quedan en `runtime/`. [Preparación y arranque](local-kiosk.md)

Siguen pendientes la revisión humana del corpus y las pruebas de micrófono, voz y avatar en el Windows del kiosco. El roadmap conserva los criterios y el informe de validación registra los ensayos locales. [Roadmap](../../ROADMAP.md) · [Validación local](../../evaluation/reports/kiosk-local-validation.md)
