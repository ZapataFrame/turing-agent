# Equivalencias de carreras en consultas generales

La normalización de abreviaturas pasa al inicio de la resolución de la pregunta, antes de la búsqueda PDF y la construcción del contexto. Se aplica a todas las categorías, no solo a duración, asignaturas y estadías. El texto visible del visitante se conserva; la búsqueda y el historial de contexto usan la forma expandida.

El vocabulario cubre IM, ITI/ITIID/TI, IMA/ITM, ISA y LCIA. `LA` requiere contexto explícito y mayúsculas para evitar cambiar artículos. No se expanden coincidencias dentro de palabras mayores y se conserva el pronombre «para ti». Se pueden expandir varias carreras en una misma pregunta sin atribuirlas a una sola.

Verificación: 36 pruebas de abreviaturas, recuperación académica, consultas rápidas y API/PDF aprobadas. Los nuevos casos comprueban que docentes, requisitos, direcciones y becas de cada carrera llegan a la recuperación con su nombre completo; verifican también palabras mayores, artículos, pronombres, puntuación y expansión idempotente. Las pruebas usan modelos simulados; no acreditan que el corpus contenga respuesta a toda pregunta. Se reinició el kiosco local para aplicar el cambio. Sin commit ni publicación.
