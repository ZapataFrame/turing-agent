# Catálogo de conocimiento del kiosco

El servidor de `apps/backend/` sirve la consulta en `/` y monta `apps/knowledge_admin/` en `/admin/`. El enlace **Administración** abre el formulario de acceso. Toda carga, edición o retirada requiere sesión de mantenimiento y validación de origen y CSRF.

El portal registra los PDF en el catálogo SQLite. El trabajador de `ingestion/` guarda el original por su SHA-256, extrae los bloques por página, construye fragmentos y calcula los embeddings con Ollama. El panel muestra el progreso en el lote y agrupa los resultados en disponibles, con errores y deshabilitados. El catálogo publica una versión cuando tiene procedencia admitida y extracción completa: un original institucional público o un documento del prototipo autorizado mediante un manifiesto explícito vinculado a su hash. Una carga local puede quedar preparada y deshabilitada hasta vincular un manifiesto coincidente por SHA-256. Si falla una sustitución, la versión anterior sigue activa.

## De la pregunta a la respuesta

```mermaid
flowchart LR
  Q["Pregunta por voz o texto"] --> S["Referente y periodo de la sesión"]
  S --> W["Referencia web para orientación"]
  S --> R["Búsqueda híbrida en PDF"]
  R --> N["Pasajes recuperados y vecinos relevantes"]
  N --> F["Dato explícito o selección acotada con Ollama"]
  W --> V["Respuesta y citas verificadas"]
  F --> V
  V --> U["Texto y voz"]
```

El backend resuelve seguimientos en español con la última pregunta que obtuvo una respuesta respaldada. Un saludo recibe orientación y una pregunta sin referente pide el trámite o el ciclo. El historial se mantiene en memoria de la sesión y se borra al reiniciarla o terminarla.

La búsqueda híbrida combina coincidencias léxicas y semánticas en los PDF activos. Para solicitudes como fechas, montos y requisitos puede traer hasta dos pasajes contiguos de los primeros resultados. Cada pasaje conserva su propia página. Las convocatorias con listas distintas se muestran con su título y cita. Cuando un importe o una fecha resulta ambiguo entre convocatorias, el kiosco pide precisar la modalidad.

Los datos explícitos se leen del fragmento. Para otras consultas, Ollama selecciona frases numeradas sobre un máximo de 12 segmentos y 2,200 caracteres de texto documental. Para fechas, montos, duraciones y tipos de correo, la respuesta seleccionada debe contener el tipo de dato pedido. La API comprueba las referencias antes de mostrar la respuesta o reproducirla por voz. [Decisión y alternativas](../decisions/0013-conversational-evidence.md)

Las consultas generales y los seis accesos rápidos recorren el mismo catálogo PDF activo que las preguntas escritas. No responden desde los textos de `config/kiosk-references.json`; ese archivo se conserva para la ubicación auxiliar y como antecedente. Al retirar un PDF se retira también su evidencia para esas consultas. La recuperación y la selección de pasajes determinan la respuesta y sus citas.

Cuando el visitante formula dos preguntas claras, el kiosco puede citar la página de orientación para una y un PDF para la otra. Si solo hay evidencia para una parte, responde esa parte e indica cuál falta.

Los PDF del perfil experimental sirven para evaluación. La revisión manual por digest corresponde al corpus de demostración JSON de M1. [Operación](../operations/local-pdf-rag.md) · [Decisión técnica](../decisions/0012-local-pdf-rag.md) · [Corpus de demostración](m1-corpus-review.md)

## Verificación

La integración HTTP cubrió una carga con dos PDF distintos de una misma procedencia, un duplicado y un archivo inválido. Los dos archivos válidos se publicaron automáticamente y la consulta citó una página. Otro caso verificó que una sustitución parcial deje activa la versión anterior. En Brave se verificó el recorrido desde el kiosco hasta el acceso y la carga múltiple.

En un catálogo temporal aislado se cargó la convocatoria pública de instructores SOLIDWORKS CSWA de mayo de 2026 desde `/admin/`. Docling y Qwen3 Embedding procesaron el PDF y la versión quedó activa. Phi-4 Mini respondió que el taller duraba 40 horas y citó la página 1. Ante una consulta por disponibilidad actual, el kiosco devolvió falta de evidencia vigente.


Actualización del 28 de noviembre de 2026: los seis accesos de consultas rápidas envían preguntas al flujo de conversación y recuperación de los PDF activos. No devuelven el texto de `config/kiosk-references.json`. La ubicación general conserva el endpoint auxiliar de mapa, pero el botón consulta el corpus. La respuesta requiere evidencia recuperada y, cuando no existe extracción directa, el modelo local; una pregunta sin evidencia no usa el texto web como respaldo alternativo. Las citas preservan `synthetic_demo` para los documentos elaborados.
