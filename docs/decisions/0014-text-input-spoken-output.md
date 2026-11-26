# 0014 — Consulta por texto y respuesta por voz

Estado: aceptada por aclaración explícita del usuario el 2026-11-26;
implementada en la rama `codex/character-personalities`; revisión e integración pendientes.

## Contexto y decisión

El usuario aclaró que no está previsto agregar la opción Hablar. La modificación
que hizo visible ese botón había interpretado mal su comentario y se retira.
Esta decisión actualiza el alcance de entrada de voz de la decisión 0009 y M6.

- El visitante escribe su consulta o elige una consulta rápida.
- La interfaz no incluye botón Hablar, captura de audio, petición de permiso de
  micrófono ni transcripción. Tampoco invita a usar esa opción en el saludo.
- El personaje conserva su presentación y respuesta por voz, la lectura repetida
  y los controles de cancelación, con texto y fuentes visibles.
- No se requiere preparar Whisper para usar el kiosco actual.

Se retira el flujo de captura del frontend. Los adaptadores, configuración y
pruebas STT preexistentes de backend se conservan como antecedente técnico; no
se anuncian como función del kiosco ni se eliminan incidentalmente con este ajuste.
La escucha automática tampoco se incorpora. Las tareas originales de captura,
STT y selección de micrófono quedan fuera del alcance vigente.

## Verificación

El recorrido de navegador comprueba ausencia del control incluso si el backend
anuncia STT disponible, permisos de micrófono sin conceder y conservación de
consulta escrita, lectura, cancelación y cambio de personaje. Las pruebas con
motores simulados no equivalen a aceptación humana de la voz real.

Validación local del 2026-11-26: 15 pruebas de API aprobadas mediante
`UV_CACHE_DIR=runtime/cache/uv uv run --locked --offline python -m unittest tests.integration.test_kiosk_api`.
El recorrido `KIOSK_CHROMIUM=/opt/brave-bin/brave node tests/e2e/kiosk.mjs`
aprobó escritorio (1920 × 1080) y móvil (390 × 844), con generación y síntesis
simuladas. Se revisó la captura de escritorio sin control de micrófono y con
saludo que invita a escribir. `git diff --check` sin errores.
