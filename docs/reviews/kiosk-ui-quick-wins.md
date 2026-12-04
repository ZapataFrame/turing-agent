# Kiosco UPV — Entrega UI quick wins

Fecha: 2 de diciembre de 2026. Alcance ejecutado desde `/tmp/kiosk-upv-ui-ux-handoff.md`: UI-01/02/03/04/05/06/08/09/10, UI-05 completo y dependencia mínima de VOZ-05. Los estados «Corregida (técnica)» acreditan los casos automatizados y la inspección visual descritos; no representan aceptación humana, institucional o en Windows.

## Base, límites y etapas

Rama local: `codex/kiosk-ui-quick-wins`. Base: `a831fb231287207a157b719dbaa489116fb57f4d`, igual al `origin/main` local examinado. `main` local se conservó en `d9fc49ae90e345e9bfbd62469614dfe41fbcbb9f`. No se hizo fetch, push, PR, merge, release o despliegue. Git LFS activo confirmó el árbol inicial limpio; las aparentes modificaciones de avatares al inspeccionar sin el filtro no eran ediciones. No se cambiaron personajes, configuración local, corpus, selección RAG, prompts, modelos ni portal administrativo.

| Etapa | Resultado y evidencia |
|---|---|
| A | Instrucciones y base revisadas; baseline de reposo 1920/1366/390/320; matriz de estados del handoff contrastada con código. El harness baseline completo se interrumpió al coincidir con la transición del contrato; no se usa como prueba de aceptación. |
| B | f3452cb, d35a6d9: índice de completadas independiente de idempotencia/contexto, contrato de voz y cancelación por tipo. HTTP/segmentación antes de interfaz. |
| C | 9250b5c: teclado, contador, bloqueo y espera; inspección en navegador integrado y pruebas de regresión posteriores. |
| D | b305432: tarjetas como datos y cola audible exclusiva, copia local y silencio. |
| E | b305432: texto/listas/enlaces con nodos seguros y un solo aviso externo. |
| F | b305432: cuenta regresiva de vencimiento y renovación verificable. |
| G | b823c2d: inventario de selectores, retirada acotada, fuentes compartidas y correcciones de reflujo/escenario verificadas visualmente. |
| H | Suites, inspección final, límites y tabla completa de esta entrega. |

Pruebas ampliadas finales: `e3d8ec9`. Revisión de código de esta entrega: `e3d8ec9` (el commit de documentación solo añade este registro y la precisión del límite de respuesta).

## Evidencia reproducible

Entorno: Linux, uv 0.13.6, CPython 3.14.9, Node 22.22.2; Chromium local `~/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome`. Se reutilizaron las dependencias fijadas; `uv sync --locked --offline` resolvió 28 paquetes y comprobó 27 sin descargas.

```bash
UV_CACHE_DIR=runtime/cache/uv uv sync --locked --offline
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/integration
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -c 'import apps.backend.server, apps.knowledge_admin.server, deploy.run_kiosk, ingestion.pdf_rag_ingest'
KIOSK_CHROMIUM=/home/zapata/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome KIOSK_EXPECT_AVATAR=1 node tests/e2e/kiosk.mjs
KIOSK_CHROMIUM=/home/zapata/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome node tests/e2e/ui_quick_wins.mjs
KIOSK_CHROMIUM=/home/zapata/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome node tests/e2e/knowledge_admin.mjs
git diff --check
```

- Unitarias: **118 OK**. Incluyen todos los ejemplos de contrato y segmentación sin pérdida de texto Unicode hasta 8006 caracteres.
- HTTP: **42 OK**. Identidad de sesión/generación, ventana de 32 completadas tras intentos fallidos y cancelados, legado limitado a la última, contexto de dos turnos intacto, rechazo de identificador reutilizado, cancelación de síntesis, acuse tardío, fuentes no elegibles antes y después de síntesis, error de motor y reconstrucción de texto largo. La elegibilidad retirada se simula en el límite de `Conversation.eligible`; los originales operativos no se modifican.
- Chromium existente: **OK**, después de la corrección de geometría del escenario. Mantiene controles de salida, personajes reales, tamaño estable del escenario al hablar/detener, historial, mapa, enlaces, fallback y presentación móvil. El WAV técnico se amplió a 6 s para que la prueba de detener no compita con su final natural; las partes del texto largo usan 0.4 s.
- Chromium ampliado: **OK**, incluida la cancelación entre segmentos, silencio de presentación, ausencia de motor y controles sin solapamiento con zoom. Enter/IME/repetición, bloqueo, copia denegada con selección, historial audible repetible, orden de segmentos y cancelación entre partes, mute en preparación/consulta/reproducción/presentación, reactivación sin reanudación, fuentes y HTML malicioso, apertura externa interceptada sin navegación real, retención 32, error TTS, motor ausente, contador/límite nativo, movimiento reducido, zoom 200%, countdown/renovación/expiración con reloj controlado y `visibilitychange`.
- Portal Chromium: **OK**, sin cambios funcionales de administración.
- Importaciones, `git diff --check` y `git lfs fsck`: **OK**.

Los fixtures generan PDF técnicos en directorios temporales, embeddings/selector simulados y WAV técnicos en memoria. `KIOSK_UI_FIXTURES=1` solo activa textos de ensayo en `tests/e2e/fixture_server.py`; no activa Tavily ni llama a motores externos. Ninguna conversación o audio de visitantes se usa en estas pruebas. El audio no se guarda en disco.

## Presentación y accesibilidad

Capturas locales en [`runtime/ui-quick-wins/`](../../runtime/ui-quick-wins/); anteriores al retiro de CSS en `pre-css/` y baseline en `baseline/`. Las capturas son de fixtures y no forman parte del corpus. Se inspeccionaron imágenes, además de generarlas: reposo, consulta, historial/acciones, lectura anterior, silencio, error, inactividad, 1920×1080, 1366×768, 390×844 y reflujo a 320 px; zoom 200% y modal externo.

Se conservaron la paleta, tipografía y personajes. Las acciones son visibles sin hover, usan objetivos de 44 px y nombres numerados. Foco nativo, Enter/Space, Escape y retorno al enlace; no hay live region en el contador ni en cada segundo del aviso. La animación de consulta se vuelve estática con movimiento reducido. La limpieza encontró y corrigió crecimiento del estado que alteraba el personaje y solapamiento de controles al ampliar texto; hay regresiones específicas para ambos.

Inventario CSS local: `runtime/ui-quick-wins/css-inventory.json`. Compara clases literales de HTML, `className`, selectores JS y fases dinámicas; se retuvieron estados de error, disabled, foco, diálogo y voz. Se unificó el estilo de citas actuales/históricas y se retiraron reglas de ajustes, micrófono y controles abandonados. El detector mecánico se ejecutó una vez (`design-detector.json`): el texto de marca de 11.2 px se elevó a 12 px; su aviso de tarjetas anidadas corresponde al contenedor de conversación y las burbujas existentes que el alcance pide conservar. El detector no resolvió `/ui.css` como ruta de filesystem, por lo que no acredita contraste: se revisaron los tokens compartidos y el render. No se afirma certificación WCAG ni prueba con lector de pantalla real.

## Matriz final de estados

| Estado | Compositor y acciones | Salida y contenido |
|---|---|---|
| Reposo | Campo/sugerencias editables; copiar y escuchar si hay voz | Nueva consulta y terminar; historial en memoria |
| Consultando | `readOnly`, sugerencias nativamente deshabilitadas, `aria-busy`; indicador estático si se reduce movimiento | Detener, silencio y cierre disponibles; no se lanza otra consulta |
| Preparando/leyendo | Una cola; otras lecturas deshabilitadas; feedback en la tarjeta exacta | Copiar, silencio y detener; texto y contexto conservados |
| Silenciado | Consultas escritas normales; escuchar deshabilitado con explicación | Reactivar permite nuevas lecturas; no reanuda lo detenido |
| Error de voz | Se libera operación y vuelve el campo | Copia, texto, reintento y salida disponibles |
| Aviso de inactividad | Countdown derivado del vencimiento; anuncio inicial único | Continuar exige acuse del servidor; fallo conserva el plazo |
| Cerrada/vencida | Vista inicial sin respuestas previas | Cola y callbacks invalidados; no se recupera otra sesión |

## Registro completo

| ID | Observación | Estado final | Evidencia / alcance |
|---|---|---|---|
| UI-01 | Campo y sugerencias bloqueados | Corregida (técnica) | 9250b5c; `controls()` usa bloqueo nativo, `aria-busy` y sugerencias deshabilitadas; Chromium: consulta, repetición y cancelación. |
| UI-02 | Enter / Shift+Enter | Corregida (técnica) | 9250b5c; submit único, Shift+Enter, IME y repetición comprobados en `ui_quick_wins.mjs`. |
| UI-03 | Indicador de espera | Corregida (técnica) | 9250b5c; indicador decorativo y fase accesible; `consulting.png`, movimiento reducido y vuelta a reposo. |
| UI-04 | Silencio de voz | Corregida (técnica) | b305432; silencio durante consulta, preparación, reproducción, intervalo de segmentos y presentación; reactivar no reanuda; ausencia de motor explícita. |
| UI-05 | Copiar y escuchar historial completo | Corregida (técnica) | f3452cb, d35a6d9, b305432; tarjetas compartidas; 32 respuestas; HTTP de identidad/fuentes y Chromium de copiar/repetir/detener histórico, cola larga y contexto intacto. |
| UI-06 | Legibilidad y enlaces | Corregida (técnica) | b305432; `response-text.js`, listas/HTTPS/Markdown simple, HTML como texto; diálogo externo con Escape/foco, apertura detiene lectura; PDF sin aviso. |
| UI-07 | Follow-up chips | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| UI-08 | Cuenta regresiva de inactividad | Corregida (técnica) | b305432; vencimiento de servidor, aviso 30 s; reloj controlado: renovación fallida/correcta, visibilidad tras salto de reloj y expiración. `inactivity.png`. |
| UI-09 | Contador y altura del textarea | Corregida (técnica) | 9250b5c; contador UTF-16 nativo, acentos/emoji, 2000 y bloqueo de carácter extra, altura limitada y limpieza; Chromium a 320 px. |
| UI-10 | CSS obsoleto | Corregida (técnica) | b823c2d; inventario HTML/JS y estados dinámicos, 57 partes de selector retiradas; capturas pre/post; tamaños del personaje y controles con zoom comprobados. |
| UI-11 | QR | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| VOZ-01 | Latencia del avatar | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| VOZ-02 | Acento Kokoro | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| VOZ-03 | Caché de intro | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| VOZ-04 | Normalización del habla | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| VOZ-05 | Fragmentación de texto largo | Dependencia mínima corregida; resto pospuesto | f3452cb, b305432; texto >4000 leído en cola cancelable sin pérdida; límite 900 por segmento y validación WAV 16 MiB/180 s por parte. Sin optimización general de voz. |
| VOZ-06 | Entrada STT | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| VOZ-07 | Tono institucional | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| RAG-01 | Calidad de respuestas | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| RAG-02 | asks_for_offer | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| RAG-03 | Niveles en offer_programs | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| RAG-04 | Selector y formato solicitado | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| RAG-05 | Llamadas redundantes Ollama | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| RAG-06 | Memoria conversacional | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| RAG-07 | Referencias y seguimiento | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| RAG-08 | Preguntas múltiples | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| ADM-01 | Estado operativo y consultas | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| ADM-02 | Metadatos de versiones | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| ADM-03 | Reprocesar y reindexar | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| ARQ-01 | Componentes y Docker | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| ARQ-02 | Loopback | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| ARQ-03 | Multi-kiosco | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| ARQ-04 | Almacenamiento distribuido | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| OBS-01 | Documentación y trazabilidad | Trazabilidad de este lote; sin cierre global | ADR 0022, contrato `voice`, casos, pruebas, commits y registro completo en este documento. |
| OBS-02 | Telemetría | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| OBS-03 | Harness de evaluación | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| OBS-04 | Métricas y logs | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |
| OBS-05 | CI pragmática | Pospuesta / fuera de este lote | Sin cambios; conserva prioridad y plazo del registro original. |

## Límites de aceptación

La disponibilidad local de Kokoro no incluye entorno ni pesos en este checkout; no se descargaron como parte del lote. Queda pendiente la escucha con Kokoro real, dispositivos físicos y el equipo Windows, y la aceptación de profesores/visitantes. LivLiv se verificó con los paquetes locales reales y Chromium. Los ensayos de audio prueban protocolo, exclusión, orden, cancelación y límites; no certifican acento, calidad perceptiva ni latencia con modelos reales. No se cierran VOZ-01/02/03/04 ni el alcance general de VOZ-05.


## Segunda revisión: anotaciones sobre las capturas

2 de diciembre de 2026. Se atendieron las dos capturas anotadas aportadas por el usuario, sobre la base `df1e812`, en la misma rama local. Implementación: `c232a09`.

Antes de modificar el campo se prepararon y mostraron tres imágenes de propuestas, cada una con los estados disponible y bloqueado: [superficie clara](../../runtime/ui-feedback/proposals/option-1.png), [contraste profundo](../../runtime/ui-feedback/proposals/option-2.png) y [borde definido](../../runtime/ui-feedback/proposals/option-3.png). Son maquetas HTML aisladas renderizadas con la fuente del proyecto; no capturas de funcionalidad implementada. Sin una elección recibida durante el trabajo se tomó la propuesta 1 como base, comunicando esa suposición. El borde final se afinó para alcanzar un contraste de 3.30:1 con blanco.

| Corrección de las imágenes | Resultado | Evidencia |
|---|---|---|
| Copiar y escuchar como iconos superiores en cada mensaje | Corregida: acciones circulares de 44 px, nombre accesible y ayuda al pasar el puntero. Escuchar alterna con detener en el mismo botón durante la lectura; copiar muestra una palomita durante dos segundos, sin texto de éxito visible. | `response-card.js`, `icons.js`; Chromium original, quick wins y anotaciones. |
| Silencio junto al personaje | Corregida: toggle circular bajo Personalizar; cambia su icono y `aria-pressed`. La disponibilidad se comunica mediante nombre/ayuda y estado accesible, sin franja bajo el compositor. | `manual-pending.png`, `manual-answer.png`; pruebas de posición y regresión de silencio. |
| Retirar el apartado debajo del campo | Corregida: se retira el bloque visible de atajos y voz. El contador se integra en el campo; la ayuda de teclado permanece accesible para tecnologías de asistencia. | `index.html`; comprobación de ubicación y ausencia del bloque anterior. Este ajuste visual sustituye la indicación visible del handoff inicial por la petición nueva del usuario. |
| Campo disponible/bloqueado sin degradado | Corregida con propuesta 1: blanco disponible; lavanda sólido bloqueado, candado, texto de estado, cursor `not-allowed` y caret transparente. Detener continúa activo. | Tres propuestas previas; `available-1366.png`, `blocked-pending-1366.png`; contraste de texto 7.21:1 disponible y 7.25:1 bloqueado. |
| Mensaje provisional al enviar | Corregida: burbuja con texto de espera y tres puntos animados, ligada a la operación vigente; se sustituye por la respuesta en el mismo nodo. | `ui_annotations.mjs`: identidad del nodo, sin botones de respuesta incompleta, retiro en éxito, error, detener, nueva consulta y cierre; ninguna respuesta tardía reaparece. |
| Movimiento reducido y fallo de Detener | Corregida: puntos estáticos con movimiento reducido; un fallo de confirmación de Detener también retira la animación y ofrece Nueva consulta como recuperación. | Chromium de anotaciones con red y respuestas controladas. |

Verificación de este incremento: **118 pruebas unitarias y 42 HTTP correctas**, importaciones/sintaxis y `git diff --check` correctos; **tres recorridos Chromium correctos** (`kiosk.mjs`, `ui_quick_wins.mjs`, `ui_annotations.mjs`). El portal no se modifica en este incremento y conserva la validación del lote anterior. Las pruebas usan corpus y motores técnicos simulados, con personajes LivLiv locales reales. No se afirma escucha con Kokoro real ni aceptación humana.

Capturas y logs locales: [`runtime/ui-feedback/`](../../runtime/ui-feedback/). El detector se ejecutó para esta revisión: sus avisos de tarjetas anidadas y puntos animados corresponden a la conversación existente y a la animación solicitada expresamente. Los puntos solo existen durante una consulta activa y se vuelven estáticos con movimiento reducido; no representan porcentaje ni progreso medido. La lectura del stylesheet compartido `/ui.css` está limitada en el detector, por lo que el contraste se comprobó también con los colores reales.


## Tercera revisión: presencia y estado real de consulta

2 de diciembre de 2026. El usuario confirmó la propuesta 1 del campo, pidió eliminar sus textos auxiliares, convertir Personalizar en icono, bajar los botones de sesión y renovar al detectar actividad. Su última captura pidió además un aviso de inactividad sin botón ni instrucción visible, con el texto de cierre bajo la barra. Esta revisión sustituye esas partes de las especificaciones anteriores. Implementación: `927ea50` (fases) y `be37191` (interfaz, actividad y último ajuste del aviso).

| Ajuste | Resultado final | Evidencia |
|---|---|---|
| Campo de consulta | Mantiene la superficie clara/lavanda y el candado. No muestra «Tu pregunta» ni instrucciones dentro del campo; bloqueado muestra «Consulta en curso». Conserva etiqueta programática y contador. | `session_presence.mjs`: texto y estructura del campo; capturas `layout-1366.png` y `web-phase.png`. |
| Personalizar y botones de sesión | Personalizar usa un icono SVG de personajes, con nombre accesible. Nueva consulta y Terminar sesión se alinean más abajo en la cabecera, con adaptación a ancho estrecho y zoom. | Captura de composición, recorrido original del kiosco y comprobación geométrica de cabecera. |
| Preview de respuesta | Fases reales de revisión, documentos locales, búsqueda web, lectura de fuentes y preparación. «Internet» solo aparece cuando el backend inicia esa vía, nunca por demora o configuración habilitada. | Commit `927ea50`, contrato `query-status`, pruebas HTTP de proveedor simulado y fases del navegador. El polling no cuenta como actividad ni renueva el plazo. |
| Aviso de inactividad | Diálogo central transparente sobre página oscurecida/desenfocada, con «¿Sigues ahí?», segundos, barra y después «Se cerrará la sesión por inactividad». Sin botón ni instrucción visible adicional. | Capturas `idle-center-1366.png`, `idle-center-390.png`, `idle-center-320.png`; orden, transparencia, ausencia de botones y foco en encabezado comprobados. |
| Renovación y cierre | Ratón, teclado, click o toque renuevan con confirmación del servidor; solicitudes agrupadas. Entrada/salida animadas, sin movimiento al pedirlo el sistema. Al vencer se eliminan contenido y audio. | Reloj controlado: actividad, throttling, error de renovación, acuse tardío sin recuperación de contenido, vencimiento y reducción de movimiento. Escape permite continuar sin botón. |

Validación final: **118 pruebas unitarias y 44 HTTP correctas**, más recorridos Chromium correctos del kiosco, quick wins, anotaciones y presencia (`tests/e2e/session_presence.mjs`). Los fixtures de reloj simulan de forma consistente los vencimientos de sesión, actividad y voz; la regla de no acortar un plazo más reciente se mantiene. Las fases web se verifican con proveedor simulado, sin activar búsquedas externas reales ni modificar configuración. Las limitaciones de aceptación física, Kokoro real y Windows siguen vigentes.

Comando adicional reproducible:

```bash
KIOSK_CHROMIUM=/home/zapata/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome node tests/e2e/session_presence.mjs
```

Evidencia local de esta revisión: [`runtime/ui-presence/`](../../runtime/ui-presence/). El resto de IDs y observaciones pospuestas conserva el alcance del registro completo.

## Configuración del plazo de inactividad

2 de diciembre de 2026. Se ajusta UI-08 a 120 s antes del aviso y 30 s de cuenta regresiva. `idle_timeout_seconds=150` mantiene el plazo total del servidor; `idle_warning_seconds=30` configura la ventana final. Ambos admiten JSON y variables de entorno documentadas en README y `.env.example`. Se actualizó también el perfil local ignorado `runtime/kiosk.json`, sin versionarlo. Los cambios se aplican al reiniciar el supervisor.

| Ajuste | Estado | Evidencia |
|---|---|---|
| Dos minutos antes del aviso, luego 30 segundos | Corregida (técnica) | Chromium con reloj controlado: aviso ausente antes del umbral, segundos y máximo de barra correctos; actividad, renovación fallida/tardía y expiración. |
| Duración configurable | Corregida (técnica) | Segunda ejecución Chromium con total 90 s y aviso 10 s; carga y validación de variables de entorno en pruebas unitarias. |

Validación: **119 unitarias y 44 HTTP correctas**, importaciones y `git diff --check`; dos ejecuciones de `session_presence.mjs` (150/30 y 90/10). Logs locales `runtime/ui-presence/config-{unit,http,presence,custom}.log`; capturas alternativas en `runtime/ui-presence-custom/`. Son pruebas con motores simulados. No se publican cambios.

## Correcciones de tooltip y barra continua (PR #31)

El tooltip de voz se oculta al activar el toggle con ratón, teclado o toque, y con Escape. Un nuevo hover o foco de teclado permite consultar de nuevo la ayuda; el foco y `aria-pressed` se conservan. Se retira el `title` nativo para evitar un segundo tooltip y se excluye el hover persistente de pantallas táctiles.

La barra visible utiliza una transformación con Web Animations, lineal hasta el vencimiento confirmado, en lugar de actualizar visualmente el ancho cada segundo. El contador y el `progress` accesible siguen comunicando los segundos restantes. La animación se cancela al cerrar, renovar o invalidar la sesión y se resincroniza al recuperar visibilidad; con movimiento reducido se conserva un valor sin animación continua.

Verificación: Chromium de anotaciones (hover, clic, salida del puntero, foco, Escape y Space), presencia (toque, intervalos fraccionarios de 250 ms con distancias iguales, renovación, expiración y movimiento reducido) y regresión quick wins. Logs locales: `runtime/ui-presence/tooltip-fix.log`, `linear-progress.log` y `tooltip-progress-regression.log`. Se inspeccionaron las capturas del campo bloqueado y del aviso a 1366 px. Las pruebas mantienen motores simulados; este incremento no cambia backend, modelos ni configuración de tiempos.

## Lectura sin mensajes visibles de rutina (PR #31)

Se retiran visualmente de las tarjetas actuales e históricas los mensajes de preparación, reproducción y detención de lectura, incluidos «Preparando lectura de la respuesta…» y «Leyendo respuesta…». Se conserva la región de estado para tecnologías de asistencia, sin reservar espacio en la composición. Los errores y advertencias de audio siguen visibles; los controles de detener y silenciar permanecen operativos.

Evidencia: `kiosk.mjs` comprueba la lectura automática sin banner y los controles con personajes locales reales; `ui_quick_wins.mjs` retiene una solicitud de voz para verificar preparación y lectura histórica sin cambios de altura, conserva el anuncio accesible y comprueba que un error de audio vuelve a ser visible. Los recorridos usan síntesis y generación simuladas. Logs locales: `runtime/ui-presence/reading-status-kiosk.log` y `reading-status-regression.log`; capturas de lectura histórica y error en `runtime/ui-quick-wins/`.

## Separación definitiva de avisos y diagnóstico de cobertura

La revisión de las nuevas capturas mostró que ocultar los mensajes dentro de la tarjeta no resolvía de forma suficiente la presentación percibida. Ahora el código no inserta los textos rutinarios en las tarjetas: preparación, reproducción y detención se comunican por una región accesible independiente. Las tarjetas solo reciben errores o advertencias accionables. Una regla CSS impide además que los estados rutinarios antiguos ocupen espacio. Las comprobaciones Chromium verifican contenido vacío en la tarjeta, anuncio separado, altura estable y error visible. El fixture espera a que finalice la confirmación temporal de copia antes de medir la altura.

El servicio local en 8765 sirve los módulos actualizados y declara búsqueda web habilitada y configurada; una pestaña ya abierta debe recargarse para ejecutar los módulos nuevos. No se pudo inspeccionar la pestaña desde la que se generaron las capturas.

Diagnóstico local de «Quien fue alan turing?»: la recuperación devuelve becas, transporte, inscripción y trámites por el término genérico «quien». Phi-4 devuelve `{picks: [], status: needs_clarification}`. Esa rama retorna la aclaración directamente y no entra en `_missing_local`, que es la puerta de Tavily. El diagnóstico usa catálogo y modelo reales de loopback, sin solicitudes web externas. En una prueba temporal, excluyendo `quien` y `quienes` de las palabras de búsqueda, quedan `alan` y `turing` y se obtienen cero coincidencias locales en la generación 38. Evidencia local: `runtime/ui-diagnostics/alan-turing-local.json`.

Propuesta de corrección RAG, no implementada en este incremento: filtrar interrogativos de recuperación y exigir cobertura del tema o entidad; una ausencia comprobada de cobertura debe seguir la vía web ya habilitada. Reservar `needs_clarification` para preguntas realmente incompletas. Añadir casos de regresión de biografías públicas, consultas institucionales y privacidad. No convertir errores del índice/modelo ni toda aclaración en solicitudes externas.

## Ajustes finales — 3 de diciembre de 2026

El panel reduce ligeramente su espaciado y el campo integra una flecha horizontal de envío y un micrófono deshabilitado con «Próximamente». El envío se activa con texto no vacío. Durante la generación cambia a detener; durante el audio conserva la flecha. La tarjeta activa alterna escuchar/detener en un único control circular, con fondo rojo durante la lectura, también en el historial y la presentación. Copiar confirma mediante una palomita durante dos segundos, sin añadir un mensaje de éxito visible; los errores permanecen visibles.

La [decisión 0024](../decisions/0024-reload-session-recovery.md) documenta la recuperación tras recargar: se guardan solo identificadores por pestaña y la siguiente consulta sustituye su sesión anterior con contexto limpio. No se guardan preguntas, respuestas ni audio. Las miniaturas se vuelven a leer cuando cambia o se recupera un paquete local; la prueba HTTP reproduce un puntero LFS sustituido por un paquete con portada sin reiniciar el servidor.

Verificación del conjunto final: `uv sync --locked`, 119 pruebas unitarias y 45 de integración HTTP correctas; importaciones de backend, portal, supervisor e ingesta correctas. Los cinco recorridos Chromium del kiosco, administración, anotaciones, quick wins y presencia fueron correctos. Incluyen consulta tras recarga, copia sin texto de éxito, alternancia escuchar/detener, historial, inactividad y presentación adaptable. `git diff --check` y `git lfs fsck` correctos. Las pruebas usan corpus técnico y motores/proveedor simulados; los recorridos del kiosco exigen paquetes LivLiv reales. No acreditan reconocimiento por micrófono, Kokoro real, aceptación humana ni instalación en Windows.

## Correcciones de auditoría de la PR #34 — 4 de diciembre de 2026

Se conserva el cliente de embeddings en caché, pero cada reutilización consulta la identidad instalada en Ollama antes de generar el vector. Si cambia el digest, desaparece el modelo o se anuncia como remoto, la búsqueda se rechaza y la caché se invalida. Una prueba con el cliente real y transporte simulado cambia el digest entre consultas y comprueba que no se llama a `/api/embed` con la identidad incompatible; permite recuperarse al restaurar el modelo.

La preferencia «No volver a preguntar en esta sesión» se limpia después de confirmar **Nueva consulta** o **Terminar sesión**. La regresión Chromium confirma que se aplica dentro de su sesión original y vuelve a aparecer el diálogo al cambiar de identificador de sesión. Los destinos externos se simulan: la prueba no navega a sitios públicos reales.

El recorrido del kiosco permite la única casilla prevista dentro del diálogo de enlaces, mantiene la ausencia de controles adicionales en el campo de consulta y espera a que termine el cierre animado del selector antes de continuar.

Validación final: 133 pruebas unitarias, 50 HTTP, 13 de controles/captura Node e importaciones correctas; recorridos Chromium de kiosco (1920 × 1080 y 390 × 844 con paquetes LivLiv reales), preferencia de enlaces, dictado y administración correctos. `git diff --check` correcto. Se usan modelos, síntesis, micrófono y transporte simulados; no se acredita aceptación humana, acústica ni Windows. La PR #34 mantiene como base la rama de la PR #32; fusionarla no integra por sí sola esa rama en `main`.
