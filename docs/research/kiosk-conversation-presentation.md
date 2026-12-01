# Conversación y presentación del kiosco local

Fecha: 2026-11-30. Incremento de mantenimiento sobre M4–M7; no inicia un milestone ni acredita aceptación humana.

## Problema y recorrido

El visitante necesita distinguir una conversación social de una consulta documental. La entrada social debe resolverse sin recuperar documentos ni esperar al LLM. Una pregunta factual debe recuperar evidencia del catálogo seleccionado, producir una respuesta legible con la personalidad activa y conservar citas verificables. Una entrada mixta, como «Hola, ¿cuánto cuesta el examen?», sigue el recorrido factual.

Los previews incrustados en los paquetes propios son de 96 × 96 píxeles. Los mismos paquetes contienen `cover.webp` de 768 × 1152. El panel de administración mezcla controles de navegación y un campo etiquetado con alineaciones distintas. Las citas actuales apuntan al LaTeX de procedencia en lugar del PDF local consultado.

## Alternativas y decisión de implementación

| Área | Alternativas | Selección y motivo |
| --- | --- | --- |
| Entrada social | Clasificador LLM o reconocimiento local conservador | Reconocimiento local; evita latencia y funciona sin catálogo. Las preguntas mixtas pasan a recuperación. |
| Respuesta factual | Reescritura libre o composición limitada sobre evidencia validada | Composición local controlada, con hechos preservados y presupuesto de tiempo. Un JSON correcto por sí solo no demuestra fidelidad. |
| Latencia | Aumentar todos los timeouts o acotar etapas y ofrecer evidencia comprobada | Presupuestos acotados y recuperación segura, manteniendo cancelación y abstención. No prometer disponibilidad permanente del motor. |
| Preview | Ampliar el icono de 96 px, generar arte nuevo o servir una imagen existente mayor | Reutilizar el cover del paquete con límites de tamaño y validación. |
| Cita | Eliminar procedencia o separar procedencia y visualización | Conservar `source_url`; añadir `document_url` para el PDF local y su página. Solo versiones activas pueden servirse al visitante. |
| Mirada | Seguimiento global constante o interacción local del personaje | Seguimiento dentro del escenario tras pulsar, con vuelta a reposo y respeto de movimiento reducido. |
| Marca en personaje propio | Ocultar solo overlay o inspeccionar también la textura | La inspección confirmó ambas capas. Una derivación debe conservar dimensiones, transparencia y rig; comprobar visualmente una muestra antes de repetir. |

## Plan y criterios

1. Separar charla social, preguntas factuales y mixtas; probar nombre del personaje, saludos, preguntas con saludo y ausencia de catálogo.
2. Componer respuestas naturales sin introducir datos ausentes; comprobar cifras, fechas, negaciones, fuentes contradictorias e instrucciones maliciosas en documentos.
3. Acotar generación y conservar respuestas verificadas cuando el motor falle; comprobar cancelación y evitar respuestas tardías en otra sesión.
4. Servir PDF activos con enlaces a página; comprobar originales sin autenticación, retirada, IDs inexistentes y conservación de procedencia.
5. Sustituir miniaturas de baja resolución y revisar modal y administración en escritorio y móvil.
6. Preparar y verificar derivaciones visuales de modelos propios sin alterar muestras oficiales ni atribuir licencias nuevas.
7. Integrar y ensayar con motores simulados, Ollama real y navegador. Registrar resultados y límites en un informe separado.

## Fuentes y herramientas

Consultadas el 2026-11-30:

- Ollama, [salidas estructuradas](https://docs.ollama.com/capabilities/structured-outputs): admite esquema JSON y requiere validación del consumidor; no acredita fidelidad factual.
- LivLiv Player [API v0.5.1](https://github.com/livliv-dev/player/blob/v0.5.1/API.md), copia instalada `assets/avatars/node_modules/@livliv-dev/player/`: `lookAt`, seguimiento del puntero y formato del paquete.
- [Directorio skills.sh](https://skills.sh/), consultado mediante `find-skills`. Se reutilizan las skills disponibles `impeccable`, navegador e imagen; no se instalan paquetes adicionales de skills.
- Código y contratos del proyecto, decisión 0015 y manifiesto del catálogo local de 38 documentos.

El backend sigue usando Ollama local y Piper. Las tareas de edición de imágenes son preparación de assets, separadas del servicio de conversación. No se añaden servicios cloud al kiosco. La validación local no sustituye la aceptación del equipo de instalación.
