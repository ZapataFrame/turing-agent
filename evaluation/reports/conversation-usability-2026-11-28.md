# Envío y lectura de mensajes

Se vacía el compositor al enviar una consulta con sesión disponible, en lugar de esperar la respuesta. Se conserva el texto en la burbuja del visitante. Al renderizar una respuesta se desplaza el contenedor de conversación hasta el comienzo de esa respuesta y se enfoca su título sin desplazamiento adicional. La animación respeta `prefers-reduced-motion`.

La inactividad predeterminada y el ejemplo de configuración pasan de 120 a 300 segundos. La instalación local se ajustó mediante la variable de entorno correspondiente y se reinició el supervisor, sin registrar el contenido de `.env`.

Verificación: 15 pruebas de configuración aprobadas; sintaxis JavaScript correcta; recorrido de navegador aprobado en 1920×1080 y 390×844, con comprobaciones de vaciado del campo tras enviar y posición de la respuesta dentro del panel. Se conservaron los recorridos de historial, personajes y sesiones. Cambios locales sin commit ni publicación.
