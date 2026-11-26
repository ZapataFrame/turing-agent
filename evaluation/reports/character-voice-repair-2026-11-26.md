# Recuperación local de voces por personaje

Estado: cambio local sin commit ni publicación. La configuración efectiva cargaba los avatares de `runtime/kiosk-preview.json`, que carecía de campos Piper y asociaciones. `.env` añadía eSpeak y un nombre genérico como respaldo. Los tres modelos de voz personalizados ya estaban descargados en `runtime/voices/pr19/`.

Se recuperó el soporte mínimo de asociación de la rama local remota `origin/codex/characters-local-voices`, sin fusionar la PR ni incorporar sus cambios de galería. `avatar_voices` se valida y conserva al cargar presentación; `/api/health` publica `voice_id` por personaje. La interfaz cambia de voz al cargar correctamente un avatar, permite selección manual posterior y restaura la voz del personaje principal al terminar sesión aunque ese personaje ya estuviera seleccionado.

Se guardó una copia local del JSON antes de modificarlo y se retiraron únicamente los tres valores de eSpeak añadidos por este chat. Se conservaron las opciones de Ollama, el catálogo PDF y la configuración restante. Las asociaciones del perfil personalizado existente se tomaron del ejemplo de esa rama:

| Personaje | Voz |
| --- | --- |
| Jaguar chibi, personaje principal | Gevy · México |
| Jaguar UPV | Sharvard · España · masculina, hablante 0 |
| Mika Turing | Cortana · México |
| Panterita | Sharvard · España · femenina, hablante 1 |

Corrección tras `git fetch origin`: la primera revisión usó `1a45b04`, que tenía tres asociaciones. El commit posterior [acac5cd](https://github.com/ZapataFrame/turing-agent/commit/acac5cd) añade Jaguar UPV con Sharvard masculina (hablante 0) y conserva ambos jaguares. Se completó esa cuarta asociación en el perfil local, reutilizando el mismo modelo Sharvard ya verificado. No se fusionó la rama remota ni se reemplazaron los cambios locales.

## Verificación

Los hashes de los tres archivos ONNX y sus JSON coinciden con las fichas de procedencia locales. Piper produjo WAV válidos y distintos para la misma frase técnica: Gevy 3.40 s, Cortana 3.01 s y Sharvard femenina 3.36 s de audio. Tras recuperar la cuarta asociación se comprobó Sharvard masculina con otra frase técnica: WAV válido de 3.72 s. Son cuatro opciones de voz sobre tres modelos; los dos hablantes Sharvard usan el mismo ONNX. Se invocó el adaptador real del backend y su motor fue Piper. Esto verifica síntesis, no calidad perceptual, licencia o aceptación de las voces.

Pasaron 17 pruebas focalizadas y la comprobación sintáctica de JavaScript:

```bash
.venv/bin/python -m unittest tests.unit.test_kiosk_settings tests.unit.test_avatar_voice_health tests.unit.test_voice.VoiceValidationTests tests.unit.test_voice.VoiceTtsSubprocessTests
node --check apps/kiosk/kiosk.js
git diff --check
```

El test de salud ejecuta el mismo manejador en proceso y comprueba sus referencias, sin abrir sockets. Una ejecución inicial del módulo completo de voz tuvo tres errores de STT por bloqueo de sockets en el sandbox; no se declararon aprobados. No se modificó STT. No se validó el cambio visual en un navegador ni se reinició el servicio que usa el usuario: hay que reiniciarlo y recargar la página para aplicar la presentación y comprobar la selección automática.
