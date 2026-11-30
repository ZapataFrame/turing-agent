# Sistema visual del kiosco UPV

La interfaz conserva los patrones de tarjetas, radios suaves, navegación discreta y estados claros del análisis de Airbnb disponible en getdesign 0.6.26. La composición del kiosco reúne consulta, respuesta y personalización en una sola pantalla. Las miniaturas pertenecen a los personajes LivLiv del catálogo local y las fuentes de voz se prueban desde su propio control. [Referencia de getdesign](https://github.com/VoltAgent/awesome-design-md/tree/main/design-md/airbnb)

## Tokens

| Grupo | Valores |
| --- | --- |
| Marca | `--upv-primary` #610E61 para acciones principales, enlaces y selección. `--upv-heading` #4B1753 para encabezados y texto sobre lavanda. |
| Selección y contexto | Lavanda #EADFF6 para estados activos y #F7F2FA para superficies secundarias y miniaturas. |
| Superficies | #F5F5F7 como fondo, #FFFFFF para paneles y #DDDBE2 para divisores. |
| Texto | #1B2433 para lectura y #555B69 para texto auxiliar. |
| Estados | Éxito #17683F sobre #D3F1DE, aviso #75380C sobre #F3E9C0, información #3932A0 sobre #D9DFF7 y error #9D202C sobre #FDE8EA. Mantener mensajes descriptivos y foco visible. |

El kiosco y la administración comparten tipografía, logotipo, ancho base, colores y radios en [la hoja visual común](apps/shared/ui.css).

## Composición

- Paneles de 16 px de radio, controles de 10 px y sugerencias con forma de píldora. Los botones principales usan morado y contrastan con el resto de las acciones.
- La galería conserva cuatro columnas en escritorio y añade filas según el catálogo configurado, con hasta 24 alternativas además del personaje principal. Cada tarjeta tiene una miniatura propia, nombre y estado seleccionado con borde y lavanda. Los botones se recorren por teclado.
- El título precede a los paneles de consulta y asistente. Los estados de grabación, transcripción y lectura se anuncian junto al formulario. La respuesta separa texto, acciones y **Fuentes de la respuesta**, en filas con procedencia y vigencia.
- El panel del asistente muestra el personaje y la voz activos. **Personalizar asistente** abre la galería y la muestra de voz. **Más ajustes** contiene volumen, encuadre e importación. En pantallas estrechas los paneles se apilan sin desplazamiento horizontal.
- Una lista inicial de tres personajes usa tres columnas. El catálogo completo puede desplegarse con un doble clic en **En espera**; el indicador conserva su apariencia, sin estilos de botón ni animación adicional.
- El escenario del avatar crece con la altura de pantalla hasta 28 rem en escritorio y 22 rem en la vista apilada. En esta última, **Ver asistente** lleva del formulario al personaje.
- El pie del escenario indica qué está haciendo el asistente. Los mensajes accesibles siguen junto al control que inició la acción. Las confirmaciones de cancelación duran cuatro segundos y el aviso de demostración permanece visible.
- La tipografía Manrope variable se sirve desde el backend junto con su licencia OFL. Los títulos usan una escala corta y el texto de interfaz mantiene tamaños superiores en controles de interacción. [Paquete Manrope de Fontsource 5.2.8](https://www.npmjs.com/package/@fontsource-variable/manrope/v/5.2.8)

## Administración

- La cabecera usa el logotipo publicado por la UPV, texto institucional y navegación compacta. La carga usa una acción principal morada, superficies claras con bordes finos y un resumen que se apila en pantallas pequeñas. [Logotipo publicado por la UPV](https://www.upvictoria.edu.mx/wp-content/uploads/2018/09/LOGO-UPV-MODIFICADO-3-1.png) · [Referencia visual de Airbnb](https://getdesign.md/airbnb/design-md)
- El catálogo presenta el estado por documento y reserva el avance de ingesta para el lote. La carga inicia con el selector de PDF y muestra el tamaño de cada archivo. Tema y periodo se abren bajo demanda.

## Encuadre del asistente (2026-11-30)

El personaje ocupa el escenario hasta su borde inferior. En escritorio el panel se estira hasta la base de la ventana; en móvil conserva su escenario debajo de la conversación. La cámara alinea el borde inferior del dibujo y se recalcula al cambiar de personaje o tamaño, con una ampliación moderada. Personalizar asistente se agrupa con el estado en una franja superior y conserva el diálogo y retorno del foco. El aviso sobre búsqueda web se retira por solicitud del usuario; las fuentes web conservan sus citas.

La franja superior conserva una altura fija de 44 px. Los avisos se despliegan sobre el escenario sin participar en el cálculo de su altura: los estados de voz y sus mensajes no cambian las dimensiones del canvas ni el encuadre del personaje.
