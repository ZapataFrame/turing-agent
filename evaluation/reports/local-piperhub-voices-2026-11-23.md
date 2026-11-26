# Voces PiperHub: preparación local del 2026-11-23

Se descargaron 20 de los 20 modelos del [catálogo español de PiperHub](https://piperhub.org/es/voices/language/es/).
Se comprobaron 21 opciones de hablante y se registraron 21 en los dos perfiles locales.
Sharvard aporta dos hablantes. Daniela conserva la posición de voz principal. Los 17 personajes permanecen configurados.

## Preparación y procedencia

- Entorno: Windows, CPython 3.14.9, Piper 1.8.0 y el backend del proyecto.
- Modelos y configuraciones en `runtime/voices/piperhub/`, excluidos de Git.
- `catalog.json` conserva las fichas y enlaces descubiertos; `downloads.json` registra repositorio, commit, archivos y SHA-256.
- Las configuraciones se comprobaron además contra el identificador Git de su blob en el commit fijado.
- Las fichas y avisos publicados se conservan junto a cada modelo. `license_catalog` reproduce la etiqueta del catálogo; no sustituye las condiciones del autor ni constituye aprobación de uso institucional.
- `validation.json` conserva el resultado de síntesis por hablante y `registered-voices.json` su correspondencia con el selector.
- La descarga requiere conexión. La síntesis se comprobó con archivos locales, sin proveedor externo de voz.

## Validación

Cada opción sintetizó: «Hola. Soy una voz del kiosco de la Universidad Politécnica de Victoria.»
Se utilizó `apps.backend.voice.Voice.synthesize`, el mismo adaptador que usa el servidor, con su timeout de 15 segundos.
Se validó el WAV resultante y se guardó una muestra local por hablante. Es una comprobación técnica, no una aceptación humana de naturalidad o acento.

Pruebas ejecutadas:

```powershell
.\runtime\kiosk-env\Scripts\python.exe -m unittest tests.unit.test_kiosk_settings
.\runtime\kiosk-env\Scripts\python.exe -m unittest discover -s tests/integration
```

Resultado final del incremento: 14 pruebas de configuración y 28 de integración correctas. El catálogo admite hasta 32 alternativas además de la voz principal; se comprueba la publicación y selección de la última voz de un catálogo ampliado. `node --check apps/kiosk/kiosk.js` y `git diff --check` también pasan.

En el navegador local se comprobaron las asociaciones Jaguar chibi/Gevy, Mika Turing/Cortana y Panterita/Sharvard femenina, la reproducción de muestra y la conservación de ajustes en **Nueva consulta**. La galería inicia con esos tres personajes; un clic simple sobre **En espera** no cambia el catálogo, el doble clic en reposo muestra los 17 y durante la preparación de audio no lo despliega. **Nueva consulta** conserva el desbloqueo y **Terminar sesión** restaura los tres personajes y Jaguar chibi/Gevy. El indicador sigue siendo un párrafo, sin transición ni animación. La comprobación de inactividad se limita a la ruta compartida de reinicio y las pruebas de sesión; no se midió otro periodo de inactividad en esta revisión visual.

La suite unitaria completa tuvo cuatro errores en Windows (expectativas de timeout y ejecutables simulados de Unix) y una prueba omitida; no se declara esa suite completa como aprobada. Las verificaciones específicas de configuración y la suite de integración sí pasan. No se realizó aceptación humana en el equipo de instalación.

La configuración reproducible de presentación se conserva en `config/characters-voices.windows.example.json`; `config/piperhub-voices.json` publica procedencia, revisiones y hashes. En la preparación del 2026-11-23 los originales LivLiv, pesos, muestras e inventarios personales permanecían en `runtime/`, fuera de Git.

Actualización del 2026-11-25 por solicitud del usuario: se incluyen copias idénticas de nueve exportaciones propias y de los 20 pesos Piper en `assets/presentation/`, con binarios mediante Git LFS. El perfil y el inventario apuntan a esas rutas; se conservan los metadatos y los avisos de origen disponibles. Los ocho personajes de muestra se siguen preparando desde LivLiv. Las muestras y los inventarios con rutas personales permanecen locales. Esta incorporación no modifica los motores ni constituye una nueva aceptación de calidad o permisos de uso.

| Modelo / ficha | Hablantes comprobados | Síntesis |
| --- | --- | --- |
| [Julia - Spanish (ES)](https://piperhub.org/es/model/julia-spanish-es-medium/) | 1 | Correcta |
| [Esther - Spanish (ES)](https://piperhub.org/es/model/esther-spanish-es-medium/) | 1 | Correcta |
| [Adolfo - Spanish (ES)](https://piperhub.org/es/model/adolfo-spanish-es-medium/) | 1 | Correcta |
| [Davefx - Spanish (ES)](https://piperhub.org/es/model/davefx-spanish-es-medium/) | 1 | Correcta |
| [Sharvard - Spanish (ES)](https://piperhub.org/es/model/sharvard-spanish-es-medium/) | 2 | Correcta |
| [Charlie - Spanish (ES)](https://piperhub.org/es/model/charlie-spanish-es-medium/) | 1 | Correcta |
| [Cortana - Spanish (MX)](https://piperhub.org/es/model/cortana-spanish-mx-high/) | 1 | Correcta |
| [Farid Dieck - Spanish (MX)](https://piperhub.org/es/model/farid-dieck-spanish-mx-medium/) | 1 | Correcta |
| [Gevy - Spanish (MX)](https://piperhub.org/es/model/gevy-spanish-mx-high/) | 1 | Correcta |
| [Ald - Spanish (MX)](https://piperhub.org/es/model/ald-spanish-mx-x-low/) | 1 | Correcta |
| [Miro - Spanish (ES)](https://piperhub.org/es/model/miro-spanish-es-medium/) | 1 | Correcta |
| [Miro - Spanish (ES) Medium (OpenVoiceOS)](https://piperhub.org/es/model/miro-spanish-es-medium-openvoiceos/) | 1 | Correcta |
| [Daniela - Spanish (AR)](https://piperhub.org/es/model/daniela-spanish-ar-high/) | 1 | Correcta |
| [Davefx - Spanish Spain Medium (piper-voices)](https://piperhub.org/es/model/davefx-spanish-spain-medium-piper-voices/) | 1 | Correcta |
| [Carlfm - Spanish (ES)](https://piperhub.org/es/model/carlfm-spanish-es-high/) | 1 | Correcta |
| [Claude - Spanish (MX)](https://piperhub.org/es/model/claude-spanish-mx-high/) | 1 | Correcta |
| [Carlfm - Spanish (ES)](https://piperhub.org/es/model/carlfm-spanish-es-x-low/) | 1 | Correcta |
| [Mls 9972 - Spanish (ES)](https://piperhub.org/es/model/mls-9972-spanish-es-low/) | 1 | Correcta |
| [Ald - Spanish (MX)](https://piperhub.org/es/model/ald-spanish-mx-medium/) | 1 | Correcta |
| [Mls 10246 - Spanish (ES)](https://piperhub.org/es/model/mls-10246-spanish-es-low/) | 1 | Correcta |
