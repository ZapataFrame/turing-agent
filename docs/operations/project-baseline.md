# Base del proyecto y alcance para revisión

Estado: fase 0 documental completada por indicación del usuario. Datos de equipo y dirección del avatar aportados por el usuario; alcance detallado propuesto para su evaluación en M1. Sin implementación ni validación de rendimiento o audio. Las verificaciones posteriores están desglosadas en el [roadmap](../../ROADMAP.md).

## Equipo candidato

| Elemento | Información proporcionada |
| --- | --- |
| CPU | AMD Ryzen 7 5800X, 8 núcleos |
| RAM | 32 GB |
| GPU | NVIDIA GeForce RTX 4060 Ti, 8 GB de VRAM |
| Sistema operativo | Windows 11 Pro de 64 bits |
| Pantalla | MSI G273, resolución de uso 1920 × 1080 |
| Micrófono de pruebas | Integrado en los audífonos del usuario |

Esta PC es candidata, todavía no el equipo definitivo. La información es declarada por el usuario; no se ha inspeccionado el equipo ni ejecutado mediciones. La selección de modelos, cuantización y reparto de recursos entre LLM, voz y avatar requiere pruebas conjuntas.

Pendientes: confirmar PC definitiva, ubicación física, montaje y altura de pantalla, método de interacción con los controles, micrófono y altavoces del kiosco. No se ha confirmado interacción táctil.

## Entorno acústico

Probar en el lugar de instalación en un momento tranquilo y otro de mayor ruido. Comprobar que se entienden las consultas y que las respuestas se escuchan con claridad a la distancia de uso prevista. Los audífonos actuales permiten pruebas preliminares, pero no validan la instalación final.

En cada prueba registrar equipo de audio, distancia, condiciones de ruido, consultas utilizadas, errores de transcripción, comprensión de la respuesta audible y observaciones de las personas participantes. Los umbrales de aceptación quedan pendientes de acuerdo; no hay resultados medidos todavía. No conservar audio o conversaciones por defecto.

## Alcance acordado y pendientes

Las respuestas del usuario están en el [cuestionario](../architecture/m1-scope-questionnaire.md) y el [alcance consolidado](../architecture/m1-scope-and-offline.md). Prioridad: estudiantes, incluyendo aspirantes y visitantes. Primera cobertura pública: carreras, admisión y contacto, complementada por enlaces de plataformas con finalidad/uso respaldado y dirección general del campus. El objetivo posterior es ampliar trámites, servicios y orientación cuando haya evidencia suficiente.

Se solicitan nombre, cargo y carrera públicos del personal; el tratamiento del correo «solo válido para estudiantes» requiere aclaración. La necesidad de matrículas queda pendiente de definición y no se habilita mientras se aclara; no se interpreta la respuesta como exclusión definitiva. Se inicia ubicación con dirección y enlaces públicos, sin fabricar plano interno o ubicación exacta del kiosco.

El usuario autorizó una excepción acotada para fechas tentativas/simuladas de inscripción basadas en antecedentes. La [decisión 0004](../decisions/0004-m1-scope-and-tentative-dates.md) conserva pendiente distinguir estimación histórica de demostración simulada y definir rangos concretos; ninguna se presentará como calendario oficial. No se inventan otras categorías del conocimiento.

## Requisito offline acordado

Después de preparar recursos, la atención por texto, recuperación, voz, documentos descargados, mapa disponible y avatar debe funcionar localmente. Se permite conexión para preparación y actualización; abrir enlaces externos requiere Internet. La frecuencia/responsable/procedimiento de actualización no se ha acordado con la respuesta sobre fechas.

Este es un requisito confirmado, no una garantía validada. Deben comprobarse dependencias de todos los componentes, incluidos LivLiv y recursos. No activar proveedores cloud ni envíos externos implícitos. La validación posterior incluirá arranque sin Internet y revisión de conexiones externas.

## Avatar

Dirección indicada por el usuario: personaje personalizado con forma de jaguar, por su relación con la mascota universitaria según lo informado. El diseño final, nombre y recursos están pendientes. Se admite como alternativa inicial un personaje ya elaborado para avanzar.

Antes de incorporar cualquiera de las opciones: comprobar compatibilidad con LivLiv, procedencia, autoría, permisos de uso y modificación y atribuciones necesarias. Revisar por separado las condiciones del personaje, código, modelos y voces. La propuesta del jaguar no acredita autorización para utilizar un diseño o emblema institucional existente.

## Aclaraciones pendientes y seguimiento

1. Correo: distinguir contacto para consultas de estudiantes de acceso restringido a estudiantes verificados. No añadir autenticación ni publicar correos bajo una interpretación supuesta.
2. Fechas: elegir estimaciones históricas no confirmadas o demostración simulada; después fijar rangos y representación separada de fechas oficiales.
3. Definir calendario, responsable y mecanismo de revisión/actualización de fuentes reales.

La fase 0 documental sigue cerrada. M1 contiene acuerdos de alcance/requisito offline y sus aclaraciones; M6 evalúa voz, M7 personaje/derechos, M8 equipo/montaje definitivos y M9 pruebas y aceptación en sitio. Registrar respuestas no da por implementadas ni validadas esas funciones.
