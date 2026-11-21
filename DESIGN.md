# Sistema visual del kiosco UPV

La interfaz conserva los patrones de tarjetas, radios suaves, navegación discreta y estados claros del análisis de Airbnb disponible en getdesign 0.6.26. La composición del kiosco reúne consulta, respuesta y personalización en una sola pantalla. Las miniaturas pertenecen a los personajes LivLiv del catálogo local y las fuentes de voz se prueban desde su propio control. [Referencia de getdesign](https://github.com/VoltAgent/awesome-design-md/tree/main/design-md/airbnb)

## Tokens

| Grupo | Valores |
| --- | --- |
| Marca | `--primary` #610E61 para acciones principales, enlaces y selección. `--secondary` #4B1753 para encabezados y texto sobre lavanda. |
| Selección y contexto | `--lavender` #EADFF6 para estados activos y `--soft-lavender` #F0EBF5 para superficies secundarias y miniaturas. |
| Superficies | `--background` #E7EBEF como fondo, `--surface` #F6F6F7 en controles y `--elevated` #FFFFFF para paneles. |
| Texto | `--text` #1B2433 para lectura y `--muted` #6B7280 para texto auxiliar sobre blanco. |
| Estados | Éxito #17683F sobre #D3F1DE, aviso #8D3F10 sobre #F3E9C0, información #3932A0 sobre #D9DFF7 y error #B42332 sobre #FDE8EA. Mantener mensajes descriptivos y foco visible. |

## Composición

- Paneles de 16 px de radio, controles de 12 px y sugerencias con forma de píldora. Los botones principales usan morado y contrastan con el resto de las acciones.
- La galería conserva cuatro columnas y dos filas para los ocho personajes. Cada tarjeta tiene una miniatura propia, nombre y estado seleccionado con borde y lavanda. Los botones se recorren por teclado.
- El formulario precede a las consultas rápidas. Los estados de grabación, transcripción y lectura se anuncian junto al formulario. La respuesta separa texto, acciones y **Fuentes consultadas** con su vigencia.
- El panel del asistente muestra el personaje y la voz activos. **Personalizar asistente** abre la galería y la muestra de voz. **Más ajustes** contiene volumen, encuadre e importación. En pantallas estrechas los paneles se apilan sin desplazamiento horizontal.
- El escenario del avatar crece con la altura de pantalla hasta 28 rem en escritorio y 22 rem en la vista apilada. En esta última, **Ver asistente** lleva del formulario al personaje.
- El pie del escenario indica qué está haciendo el asistente. Los mensajes accesibles siguen junto al control que inició la acción. Las confirmaciones de cancelación duran cuatro segundos y el aviso de demostración permanece visible.
- La tipografía Manrope variable se sirve desde el backend junto con su licencia OFL. Los títulos usan una escala corta y el texto de interfaz mantiene tamaños superiores en controles de interacción. [Paquete Manrope de Fontsource 5.2.8](https://www.npmjs.com/package/@fontsource-variable/manrope/v/5.2.8)
