# Tavily: integración local y pruebas simuladas

Fecha: 2026-11-30. Implementación por solicitud del usuario, preparada para revisión en una rama de publicación. El proveedor elegido se registra en la [decisión 0018](../../docs/decisions/0018-tavily-web-fallback.md).

## Resultado

El perfil PDF consulta su catálogo y solo ante ausencia explícita de cobertura llama a Tavily Search y Extract. Ollama lee la evidencia y el compositor conserva los hechos y referencias. Las citas web llevan origen, dominio, URL, hash de contenido y consulta; no se incorporan al corpus. Una pregunta doble conserva fuentes locales y web. Saludos, datos privados, aclaraciones, conflictos detectados y fallos del modelo/índice no activan búsquedas por sí solos.

La clave se carga desde `.env`/entorno, separada de la configuración serializada del supervisor. La salud informa habilitación y presencia de clave para el perfil PDF, sin exponerla ni fingir una autenticación. La interfaz anuncia la posibilidad de buscar antes del envío y muestra fuentes diferenciadas. El servicio local fue reiniciado con el código nuevo; la configuración Tavily queda preparada y deshabilitada, con clave vacía.

## Evidencia ejecutada

Entorno de desarrollo Linux, CPython 3.14 y dependencias del lockfile. No se añadieron dependencias. Los servidores HTTP de prueba y Chromium se ejecutaron en un entorno con puertos locales permitidos. Un primer intento de la suite unitaria dentro del sandbox quedó esperando una notificación de `asyncio.to_thread`: se detuvo y se repitió fuera de esa restricción. No se atribuye esa espera a Tavily ni al producto.

| Comando desde la raíz | Resultado |
| --- | --- |
| `UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest discover -s tests/unit` | 161 pruebas; OK, una omitida. |
| `UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest discover -s tests/integration` | 34 pruebas; OK. |
| `UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python scripts/check_m1_artifacts.py` | 10 esquemas, 33 casos de contratos, 10 documentos, 15 entidades, 5 relaciones y 22 casos comprobados. Sin capturas ni aprobación humana del corpus M1. |
| `KIOSK_CHROMIUM=/usr/bin/brave KIOSK_EXPECT_AVATAR=1 node tests/e2e/kiosk.mjs` | OK en 1920 × 1080 y 390 × 844. Incluye aviso, fuentes web simuladas, dominio, fecha y destino externo; sin solicitudes externas del navegador. |
| `KIOSK_CHROMIUM=/usr/bin/brave node tests/e2e/knowledge_admin.mjs` | OK: identidad, filtros, carga, eliminación, duplicados y móvil. |
| `git -c filter.lfs.process= -c filter.lfs.required=false diff --check` | Sin errores de espacios. Los filtros LFS se omiten solo para esta lectura porque `.git/lfs/tmp` es de solo lectura en el sandbox. |

Pruebas específicas: `tests/unit/test_web_search.py`, `tests/unit/test_kiosk_settings.py` y `tests/integration/test_web_fallback.py`. Cubren endpoints fijos y autenticación, desactivación y clave ausente, privacidad antes de emitir HTTP, dominios UPV, URLs privadas/credenciales/puertos, DNS mixto público/privado, dos fuentes, rechazo de snippets y URLs sustituidas, otro año, contenido excesivo, cuota, redirección API, JSON inválido, elegibilidad de citas, prioridad local, fallo de índice/modelo, consulta mixta y cancelación.

Las capturas `runtime/browser/web-sources-mobile.png` y `web-sources-desktop.png` se inspeccionaron visualmente: enlace, metadatos y aviso legibles, sin desbordamiento horizontal. Son evidencia de presentación con datos simulados; se toman después del caso de fallo deliberado del avatar y no acreditan render del personaje en esas dos capturas. El recorrido previo exige carga real de los paquetes propios.

## Pendientes y límites

- No había `TAVILY_API_KEY` al verificar el entorno; no se emitieron búsquedas reales ni se consumieron créditos. Falta configurar cuenta/clave, revisar condiciones y comprobar búsqueda, extracción, cuotas y relevancia con fuentes reales.
- Límites y estado de interfaz del MVP están en la decisión 0018. No se acreditan todos los casos WEB-01–WEB-24 con datos reales, paginación PDF externa, estados de fase detallados ni extractos expandibles.
- El filtro privado es conservador; no se presenta como anonimización universal. La extracción es gestionada por Tavily: el kiosco no controla sus redirecciones internas ni acredita vigencia por la fecha de consulta.
- Falta validación Windows, equipo definitivo, revisión humana y aceptación. Las pruebas técnicas no cierran milestones ni acreditan integración remota.

Activación y diagnóstico en la [guía Tavily](../../docs/operations/tavily-web-search.md).

## Preparación para publicación

El 2026-11-30 se configuró la credencial aportada por el usuario únicamente en `.env`, se habilitó el respaldo web y se protegió el archivo con permisos 600. `.env` está excluido de Git. La carga de configuración reconoce el perfil PDF y el proveedor habilitado con clave presente; no se verificaron autenticación ni créditos mediante llamadas reales. El estado sin clave descrito arriba corresponde al ensayo inicial.

Antes de publicar se repitieron las 161 pruebas unitarias (una omitida), las 34 de integración, el comprobador M1 y ambos recorridos de navegador: todos finalizaron correctamente. `git diff --cached --check` no encontró errores y `git lfs fsck` verificó los objetos locales. Estos resultados no acreditan aceptación humana ni instalación definitiva.

## Corrección de noticias fechadas y ensayo real

El 2026-11-30 se reprodujo el caso «¿Qué pasó el día de ayer en Ciudad Victoria?». La recuperación admitía documentos que coincidían solo con palabras genéricas, sin cubrir el suceso. Se añadió verificación de fecha completa y lugar antes de la selección local, resolución de fechas relativas con calendario `America/Monterrey`, búsqueda `news` con fecha explícita y verificación del contenido extraído. Habilitar Tavily ya no reduce de 35 a 20 s el presupuesto local.

Pasaron 167 pruebas unitarias (una omitida) y 35 de integración mediante los comandos completos de CONTRIBUTING.md; incluyen la regresión HTTP con un PDF local que menciona Ciudad Victoria, prioridad de noticias locales pertinentes, otras fechas/lugares, cambio de mes/año y calendario local frente a UTC.

Con la credencial local se emitieron tres llamadas Search y dos Extract durante el diagnóstico: las llamadas completadas por el adaptador devolvieron HTTP 200. Una ejecución completa tardó 3.49 s y no aceptó fuentes que respaldaran fecha y lugar. Un intento del instrumento de diagnóstico se detuvo tras Search por tratar un metadato nulo como texto; se corrigió el instrumento y se repitió. La última lectura obtuvo una página de opinión sobre reparto plurinominal, sin respaldo suficiente de la pregunta; no se usó para responder. Esto acredita autenticación y operación acotada de Search/Extract, no cobertura de noticias ni cuotas futuras. No se almacenaron páginas ni credenciales en el corpus.

El recorrido completo aislado con el catálogo operativo y motores reales recuperó cinco candidatos PDF; ninguno cubría fecha y lugar. Activó Search y Extract (HTTP 200 en ambos), descartó la página sin respaldo suficiente y respondió «No encontré una fuente pública que permita confirmar ese dato.» en 7.33 s, sin el mensaje de fallo de interpretación. Este recorrido añadió una llamada Search y una Extract: total del diagnóstico, cuatro Search y tres Extract. La sesión activa del visitante no se utilizó para el ensayo.

## Retirada de tiempos máximos por solicitud del usuario

La decisión 0019 retira los plazos del recorrido de consulta: selección, composición, Tavily HTTP/DNS y duración total. La configuración predeterminada y el `.env` local usan `UPV_KIOSK_REQUEST_TIMEOUT_SECONDS=0`; el adaptador Ollama lo interpreta como ausencia de timeout. El navegador y las sesiones pausan la inactividad durante el procesamiento y conservan Detener, Nueva consulta y cierre. En este ensayo, la reproducción se liberaba al recibir la confirmación de fin. La [corrección posterior](../../docs/decisions/0019-unlimited-query-processing.md) también libera la reproducción si falta esa confirmación.

Verificación: 167 pruebas unitarias (una omitida), 36 de integración y recorrido e2e del kiosco en escritorio/móvil, todos correctos. La regresión supera una inactividad simulada de 25 ms, completa la consulta y cancela otra sin plazo. Se verifican peticiones Tavily sin timeout HTTP y sin plazo de extracción impuesto por el kiosco. Los presupuestos anteriores de este informe son históricos.
