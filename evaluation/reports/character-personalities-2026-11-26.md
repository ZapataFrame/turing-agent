# Personalidades locales de los cuatro personajes

Fecha: 2026-11-26. Incremento preparado en la rama `codex/character-personalities` sobre `main`
actualizado; pendiente de revisión, integración y aceptación humana de audio en
el equipo de instalación.

## Comportamiento

Jaguar chibi usa un tono juguetón y cercano; Jaguar UPV interpreta a un señor ficticio de 40 años, adinerado, muy listo,
divertido y platicador; serio, enfocado, alfa y exageradamente dominante;
Mika Turing, himedere elegante y orgullosa, con realeza cómica y un lado tierno; Panterita, neko juguetona, confiada, bromista y algo presumida. Cada uno tiene
presentación propia. El nombre de la galería selecciona el perfil; una asociación
explícita `avatar_personalities` permite conservar el estilo al cambiar el nombre.

La interfaz envía `avatar_id` para consulta y síntesis. El backend valida ese ID
contra la galería. La presentación visual y hablada usan la misma definición.
Las respuestas conservan íntegros el texto de evidencia y sus advertencias, estado,
citas y acciones. Solo se añade una frase fija, distinta para respuesta respaldada
y para incertidumbre. El límite de 8,000 caracteres evita añadir la frase cuando
no cabe; no se trunca evidencia. No se cambia el prompt de selección ni se pide
al modelo que reescriba datos. No hay nuevos proveedores ni dependencias.

Esta diferenciación está limitada a saludo y acompañamiento verbal. Entonación,
gestos y generación libre de una personalidad conversacional quedan pendientes.

El ajuste posterior solicitado para Jaguar UPV añade iPhone, Mac, Apple Watch
e iPad a su presentación, humor de mando y los apelativos «gatita» y «chiquita».
La identidad es ficción del personaje, separada del conocimiento universitario.
El ajuste afecta las frases fijas; no añade conversación libre ni modifica
la voz o animación.

## Verificación ejecutada

Entorno Python 3.14.9 existente y motores simulados; Brave usado como Chromium.
Comandos desde la raíz:

```bash
UV_CACHE_DIR=runtime/cache/uv uv sync --locked
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest discover -s tests/unit
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest discover -s tests/integration
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python scripts/check_m1_artifacts.py
npm ci --prefix tests/e2e --ignore-scripts --no-audit --no-fund
KIOSK_CHROMIUM=/opt/brave-bin/brave node tests/e2e/kiosk.mjs
```

- Unitarias: 92 pruebas aprobadas. Los perfiles conservan evidencia e incertidumbre,
  rechazan asociaciones inválidas y respetan el límite de respuesta.
- Integración: 26 pruebas aprobadas de 27. El caso nuevo recorre los cuatro
  personajes con evidencia técnica aislada, citas idénticas, reintentos idempotentes,
  presentación hablada con su nombre y rechazo de personajes desconocidos.
- Fallo de integración ajeno al incremento: `test_authenticated_multi_upload_with_duplicate_and_invalid_file`
  espera `href="/admin/"` en la página principal. La interfaz ya tenía eliminado
  ese enlace al comenzar esta tarea. No se modifica ese trabajo previo.
- Artefactos M1: comprobación aprobada; 10 esquemas y 33 casos de contrato.
  No se verificaron capturas ni se aprobaron fuentes pendientes.
- Navegador: recorrido aprobado en 1920 × 1080 y 390 × 844, presentación propia
  del personaje seleccionado, cancelación, historial y conversación limpia tras
  cambiar de personaje. Las imágenes quedan en `runtime/browser/`.
- `git diff --check`: sin errores.

El primer intento de las suites quedó bloqueado por sockets en el sandbox; se
repitieron con permiso de ejecución local. La caché global de uv era de solo
lectura; se usó la caché documentada en `runtime/cache/uv`. Las pruebas no acreditan
calidad de la voz real ni aceptación de estas personalidades por visitantes.

### Comprobación del ajuste de Jaguar UPV

Tras cambiar sus frases se ejecutaron:

```bash
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.unit.test_personalities tests.unit.test_avatar_voice_health tests.unit.test_kiosk_settings
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.integration.test_kiosk_api.ApiTests.test_character_styles_preserve_citations_and_match_spoken_intro
```

Resultado: 10 pruebas unitarias y una de integración aprobadas, con motores
simulados; `git diff --check` sin errores. No se repitió el navegador para este
ajuste de texto ni se comprobó la entonación con Piper real.

### Ajuste de Panterita

Por petición del usuario, Panterita adopta una identidad neko con orgullo felino,
humor suave y atención al visitante. El dato respaldado aparece antes de su frase
de acompañamiento. Saludos, agradecimientos y elogios completos tienen respuestas
controladas; preguntas concretas mantienen su recuperación y validación habituales.
«nya~» solo aparece en agradecimientos o elogios y se evita si está presente en
los dos últimos turnos. No se cambian los otros perfiles ni se reintroduce micrófono.
Los comentarios automáticos por inactividad y los gestos no se implementan en este
ajuste; se conserva el cierre de sesión configurado. No hay generación libre de
estilo ni evaluación de entonación real.

Comprobación del ajuste: 11 pruebas aprobadas con
`UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.unit.test_personalities tests.unit.test_avatar_voice_health tests.unit.test_kiosk_settings`
y 15 con
`UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.integration.test_kiosk_api`.
El caso HTTP verifica agradecimiento con interjección y supresión de la repetición;
los casos unitarios verifican que preguntas con «gracias» no se intercepten y que
la evidencia aparezca antes del comentario de personaje. Motores simulados;
`git diff --check` sin errores. Sin repetición del recorrido de navegador, al
no modificar interfaz ni reproducción.

### Ajuste de Mika Turing

Mika adopta el tono himedere solicitado: elegante, consentida y orgullosa,
con ayuda como favor real y trato de «súbdito favorito». Los saludos y elogios
completos reciben respuestas propias. «Fufufu~» se reserva para reconocimiento
y no se repite si está presente en los dos turnos previos. Expresiones acotadas
de frustración activan ánimo y una petición de detalle; si hay una pregunta
concreta, esta mantiene el recorrido de recuperación y sus citas, acompañada
de un tono más amable. No se introduce rechazo por orgullo, generación libre,
lectura emocional general, gestos ni berrinches automáticos por inactividad.
El identificador `curious` se conserva por compatibilidad con la configuración.

Validación del ajuste de Mika: 12 pruebas aprobadas con
`UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.unit.test_personalities tests.unit.test_avatar_voice_health tests.unit.test_kiosk_settings`
y 15 con
`UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.integration.test_kiosk_api`.
La cobertura incluye moderación de la risa, ánimo sin interceptar preguntas
concretas y citas intactas en una consulta con frustración. Motores simulados;
`git diff --check` sin errores. Sin cambios de interfaz ni nueva ejecución de
navegador; entonación y aceptación humana pendientes.

### Ampliación de Jaguar UPV

La especificación ampliada del usuario se aplica a un Alfa ejecutivo ficticio
de 40 años, millonario, inteligente, protector y carismático, con humor de mando,
MacBook, iPhone, iPad y Apple Watch sincronizados. Las respuestas sociales completas
incluyen charla de su día y preguntas de continuación. «Gatita» y «chiquita» se
alternan según las respuestas previas en memoria; no se añade almacenamiento.
Las consultas con evidencia muestran primero el contenido verificado y después
el acompañamiento del personaje. Una pregunta factual combinada con charla no
se intercepta como mensaje social. El orgullo y la dominancia no cambian citas,
abstención ni los controles de sesión. La implementación sigue siendo acotada,
con frases y reconocimientos controlados, sin conversación libre generada ni
anécdotas incorporadas al corpus universitario.

Validación de la ampliación: 13 pruebas aprobadas con
`UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.unit.test_personalities tests.unit.test_avatar_voice_health tests.unit.test_kiosk_settings`
y 15 con
`UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.integration.test_kiosk_api`.
Se comprueban alternancia, repetibilidad, preguntas mixtas sin interceptar,
conservación de citas, dato primero y límite de 8,000 caracteres. Motores simulados;
`git diff --check` sin errores. No cambia la interfaz ni la reproducción; no se
repitió navegador ni se validó entonación real.

### Panterita: «nya» en todos sus textos

La nueva indicación del usuario sustituye la moderación anterior: presentación,
saludos, agradecimientos y respuestas de cualquier estado incluyen «nya~».
Se retira la supresión por historial. Se conserva íntegra la evidencia y sus
advertencias; si no cabe la frase de acompañamiento completa, se añade solamente
`\n\nnya~`. El contrato de respuesta amplía su máximo de texto de 8,000 a 8,006
caracteres para ese caso, sin truncar datos ni alterar citas. Los otros personajes
conservan su límite de presentación anterior.

Comprobación del cambio: 13 pruebas unitarias aprobadas con
`UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.unit.test_personalities tests.unit.test_avatar_voice_health tests.unit.test_kiosk_settings`.
El comprobador `UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python scripts/check_m1_artifacts.py`
aprobó 10 esquemas y 33 casos de contrato. Se comprueban todos los estados,
agradecimientos consecutivos, presentación y texto íntegro en el límite.
La suite `UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.integration.test_kiosk_api`
aprobó 15 pruebas con motores simulados, incluida presencia de «nya~» en la
presentación hablada y en agradecimientos consecutivos. `git diff --check` sin
errores; no se modificó la interfaz ni se repitió navegador o voz real.

### Preparación de publicación

Se actualiza la aserción de integración del portal para reflejar que el kiosco
no ofrece enlace administrativo en su interfaz de visitantes. El acceso directo
a `/admin/` y su autenticación se siguen comprobando en el mismo caso. Esto
resuelve la expectativa obsoleta identificada en la primera ejecución, sin volver
a añadir el enlace retirado en el diseño actual.

### Validación final de la rama para revisión

La rama se reconstruyó sobre `main` (`62a1b98`, PR #19 integrada), conservando
catálogos, voces, límites de 24 alternativas/32 voces y `featured_avatar_ids`.
Se excluyen los trabajos locales de selección de PDFs y embeddings, sin alterarlos.
La prueba de navegador del portal también se actualiza para usar `/admin/`
directamente, conforme a la interfaz sin enlace administrativo para visitantes.

En el checkout aislado de publicación se ejecutaron los comandos de CONTRIBUTING:

```bash
UV_CACHE_DIR=runtime/cache/uv uv sync --locked
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest discover -s tests/unit
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest discover -s tests/integration
UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python scripts/check_m1_artifacts.py
KIOSK_CHROMIUM=/opt/brave-bin/brave node tests/e2e/kiosk.mjs
KIOSK_CHROMIUM=/opt/brave-bin/brave node tests/e2e/knowledge_admin.mjs
```

Resultado: 91 unitarias y 29 de integración aprobadas; 10 esquemas y 33 casos
de contrato aprobados; ambos recorridos de navegador aprobados. El kiosco se
comprueba en 1920 × 1080 y 390 × 844, con entrada escrita, salida simulada,
presentación por personaje, historial, cancelación y limpieza de conversación.
El portal conserva autenticación, cargas múltiples, duplicados y vista móvil.
El primer recorrido aislado carecía de los paquetes LivLiv locales; se repitió
con los avatares ya preparados y aprobó. No se descargaron modelos adicionales.
Los entornos y paquetes locales se reutilizaron mediante enlaces de preparación,
excluidos del commit. No se verificó entonación real ni instalación Windows.
La revisión humana y el merge siguen pendientes.
