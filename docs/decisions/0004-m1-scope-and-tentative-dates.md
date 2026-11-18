# 0004 — Alcance inicial y excepción para fechas tentativas

Estado: decisiones explícitas del usuario registradas el 2026-11-18; modalidad de fechas y condición del correo pendientes de aclaración. No constituye implementación ni autorización de inventar el corpus completo. Complementa la [decisión 0003](0003-public-knowledge-corpus.md).

## Contexto

El usuario respondió el cuestionario: prioridad a estudiantes, primera cobertura pública de carreras/admisión/contacto y objetivo posterior más amplio; enlaces con finalidad y uso; nombres/cargo/carrera de personal; correo «solo válido para estudiantes»; dirección general del campus y enlaces públicos; atención local offline después de preparar recursos. No identifica una necesidad concreta bajo el término matrículas.

Al responder sobre actualización solicitó «datos falsos inventados» para rangos fijos tentativos de inscripción, tomando datos anteriores. Esta instrucción posterior permite una excepción limitada de fechas; no elimina la obligación de usar fuentes públicas para el conocimiento real restante.

## Decisión y separación de procedencia

1. Registrar los acuerdos y preguntas abiertas en [alcance y operación](../architecture/m1-scope-and-offline.md); mantener el cuestionario como evidencia de qué se contestó, sin sustituir respuestas libres por la opción recomendada.
2. No presentar fechas inventadas, estimadas o simuladas como calendario vigente o contenido `official_public`. Los documentos reales conservan sus fechas originales y su periodo.
3. Si se eligen estimaciones: obtener los antecedentes de fuentes históricas verificadas, documentar método y referencias, identificar la ventana como tentativa/no confirmada y revisarla antes de usarla. Un antecedente no demuestra apertura futura.
4. Si se elige demostración simulada: guardar sus fechas en un conjunto separado, identificable y seleccionable explícitamente para demostración; no mezclarlas con el corpus real ni atribuirles una fuente oficial. No afirmar generalización institucional a partir de esa prueba.
5. La distinción entre 3 y 4 fue presentada al usuario para precisar su intención; ninguna se selecciona por defecto. No generar valores concretos todavía. Los nombres de campos/tipos de procedencia se definirán en los contratos, conservando la separación de origen.
6. El resto del conocimiento sigue siendo público y verificable. La excepción no habilita inventar personas, edificios, procedimientos, mapas, requisitos o respuestas sobre la universidad.
7. Correo: no añadir autenticación estudiantil ni asumir que una declaración del visitante verifica identidad. Aclarar si la condición se refiere al destinatario del contacto o al acceso a su visualización; mientras tanto la función de mostrar correos queda pendiente.

## Consecuencias y pendientes

El requisito offline está acordado, pero no probado. Alcance ampliado, ubicación física exacta, restricción del correo, modalidad/valores de fechas y calendario/responsable de actualización conservan sus pendientes. Las tareas de contratos pueden avanzar sobre el núcleo confirmado sin introducir estas funciones ambiguas.

Las aclaraciones no son solicitudes de permiso para repetir decisiones ya tomadas: correo y modo de fechas tienen interpretaciones funcionales distintas. La documentación registra la autorización limitada del usuario; lo que falta es especificar su representación y comportamiento.
