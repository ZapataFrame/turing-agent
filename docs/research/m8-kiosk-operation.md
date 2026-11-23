# M8 — Instalación y recuperación local

El operador prepara dependencias, archivos, modelo e índice. Al arrancar, un proceso local de Ollama carga el modelo bajo demanda. El backend sirve la interfaz y comprueba el índice aprobado. La salud distingue modelo, evidencia y componentes opcionales. Un proceso de voz o avatar con fallo deja controles de texto disponibles. Inactividad y cierre invalidan trabajo asociado a la sesión y limpian el estado visual.

| Opción | Recursos, licencias y efectos operativos |
| --- | --- |
| Supervisor Python en loopback | Reutiliza Python fijado. Reinicia procesos gestionados con límite ante fallos persistentes. Permite inspección local y arranque manual desde Windows o Linux. |
| Acceso asignado de Windows y tareas programadas | Controla el entorno de escritorio y el inicio tras reinicio. Requiere comprobar la edición de Windows, cuenta operadora, políticas y permisos reales en la instalación. |

Se usa la primera opción para las pruebas locales y se mantiene la segunda como alternativa de instalación. Ninguna aporta un plano ni confirma montaje, periféricos o la ubicación del kiosco. La configuración de red y la reproducción offline se comprueban por separado. El ensayo en CPU no estima consumo del equipo objetivo.

Fuentes consultadas el 2026-11-20. [Ollama local](https://docs.ollama.com/faq), [acceso asignado de Windows](https://learn.microsoft.com/windows/configuration/assigned-access/).
