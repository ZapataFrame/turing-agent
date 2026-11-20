# M7 — Avatar y audio local

LivLiv Player dibuja un personaje en canvas WebGL2 y expone parámetros faciales. La aplicación conserva el control de reproducción con Web Audio y entrega al adaptador el nivel RMS de las muestras que se reproducen. El adaptador cambia la apertura de boca entre 0 y 1 y la restablece al cancelar. Audio y finalización se correlacionan con la solicitud.

| Opción | Derechos, recursos y preparación |
| --- | --- |
| Sena (k01), paquete oficial 0.5.1 | Personaje temporal de LivLiv para demostraciones académicas conforme a su licencia. Proporciona rig y texturas. Se conserva la atribución y se prepara localmente. |
| Jaguar personalizado | Requiere diseño autorizado, rig, texturas y verificación de derechos. El adaptador acepta otro paquete local tras aprobación. |

Se elige v0.5.1 del reproductor Apache-2.0 y Sena para ensayos académicos locales. El código de seguimiento de cara y sus dependencias quedan fuera de la integración. El consumo WebGL en Windows requiere medición junto con voz e inferencia. Si falla el avatar, la reproducción y el texto conservan su funcionamiento.

Fuentes consultadas el 2026-11-20. [API v0.5.1](https://github.com/livliv-dev/player/blob/v0.5.1/API.md), [licencia de personajes](https://github.com/livliv-dev/player/blob/v0.5.1/characters/LICENSE.md), [distribución v0.5.1](https://github.com/livliv-dev/player/releases/tag/v0.5.1).
