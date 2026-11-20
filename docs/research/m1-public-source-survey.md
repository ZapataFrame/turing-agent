# M1 — Inspección inicial de fuentes públicas

Consulta: 2026-11-18. Estado: exploración inicial, no ingesta completa ni corpus final. La política vigente es la [decisión 0003](../decisions/0003-public-knowledge-corpus.md). Las categorías y operación se evalúan con el [cuestionario M1](../architecture/m1-scope-questionnaire.md).

## Método y límites

Se consultaron las tres URLs indicadas sin credenciales mediante navegación web y una lectura HTTPS con biblioteca estándar, sin ejecutar formularios ni entrar a cuentas. Se buscó además documentación pública de la misma universidad, comprobando identidad para no mezclarla con otras instituciones que también usan «UPV».

La herramienta web agotó el tiempo de espera para las tres portadas. La consulta HTTPS directa pudo leer Eclass (HTTP 200), pero el sitio principal y SIISU produjeron `CERTIFICATE_VERIFY_FAILED: unable to get local issuer certificate` en este entorno. No se desactivó la validación TLS. Es un límite de esta consulta: no demuestra que los sitios sean inaccesibles desde otros equipos ni que su contenido sea privado.

## Registro inicial de fuentes

| ID de fuente | URL y publicador | Acceso comprobado | Uso posible y pendiente |
| --- | --- | --- | --- |
| upv-main | [Sitio UPV](https://www.upvictoria.edu.mx/) | URL indicada por el usuario; lectura original pendiente por error TLS/timeout | Fuente prioritaria para información universitaria. No se afirma haber leído portada, directorio o requisitos actuales. |
| upv-siisu | [SIISU](https://siisu.upvictoria.edu.mx/) | URL indicada; lectura original pendiente por error TLS/timeout | Examinar únicamente portada y documentación pública cuando puedan verificarse; no acceder a cuentas o expedientes. |
| upv-eclass-home | [Eclass](https://eclass.upvictoria.edu.mx/) | Portada HTML leída sin autenticación, HTTP 200 | Información pública sobre la plataforma y navegación visible; categorías no prueban oferta académica vigente. No se accedió al contenido de cursos o perfiles. |
| sic-upv | [Ficha UPV del Sistema de Información Cultural](https://sic.gob.mx/ficha.php?disciplina=&table=universidad&table_id=3497) | Página pública leída con herramienta web; fuente institucional externa | Registro de ubicación y contacto, con última modificación declarada de 2025-06-09. Requiere contraste para afirmar vigencia actual; no es plano interior. |
| upv-admission-2025 | [Convocatoria publicada en el dominio UPV](https://www.upvictoria.edu.mx/wp-content/uploads/2025/01/Final_CONVOCATORIA-PARA-NUEVO-INGRESO-SEPTIEMBRE-2025-2.pdf) | Localizada mediante índice de búsqueda; lectura original falló por timeout | Documento referido al ingreso septiembre–diciembre de 2025. Candidato histórico, no documento extraído/revisado ni convocatoria vigente de 2026. |
| upv-admission-2024 | [Convocatoria publicada en el dominio UPV](https://www.upvictoria.edu.mx/wp-content/uploads/2024/02/CONVOCATORIA-NUEVO-INGRESO-2024-UB-ING-1.pdf) | Localizada mediante índice; original no leído en esta inspección | Candidato histórico de 2024; no usar como procedimiento actual o evidencia de costos/fechas vigentes. |
| tamaulipas-transparency-upv | [Información pública de la UPV en Tamaulipas](https://transparencia.tamaulipas.gob.mx/Informacion_dependencias/universidad-politecnica-de-victoria/) | Localizada por buscador; lectura de la página falló en la herramienta web | Investigar documentos públicos y vigencia después; no se revisaron sus anexos. |

Este registro identifica fuentes, no documentos ya aprobados del corpus. Los resultados de búsqueda solo permiten descubrir candidatos; no sustituyen descargar, leer y revisar el original. Ningún recurso detrás de login se considera autorizado por pertenecer a uno de estos dominios.

## Información pública efectivamente observada

La portada de [Eclass](https://eclass.upvictoria.edu.mx/) presenta la plataforma como apoyo al aprendizaje en línea de la Universidad Politécnica de Victoria. Se observan navegación por cursos y categorías, un acceso para ingresar y el contacto institucional de administración `adm_eclass@upv.edu.mx`. El texto de portada no declara fecha de actualización del contenido observado; un copyright de pie no acredita su vigencia. No se concluye que categorías visibles sean la oferta actual, que un curso sea de acceso abierto o que se pueda consultar información de estudiantes.

Identificador de captura temporal de la portada: `upv-eclass-home`, SHA-256 HTML `59bf7b6c1edfb464ce3b51072938a77f9782733a4536b38b08dabb106ccbcd91`. La copia se usó únicamente para esta inspección y no se incluye en el repositorio. Este hash identifica los bytes leídos, pero sin una captura durable no basta para reconstruirlos; al incorporar el documento se debe guardar la captura en `runtime/` y su referencia de procedencia.

La [ficha del SIC](https://sic.gob.mx/ficha.php?disciplina=&table=universidad&table_id=3497) identifica la universidad en Victoria, Tamaulipas, y publica la dirección Av. Nuevas Tecnologías 5902, Parque Científico y Tecnológico de Tamaulipas, carretera Victoria–Soto la Marina km 5.5, CP 87138. Declara como última modificación el 9 de junio de 2025. Es una referencia pública de ubicación general con antigüedad explícita; no confirma edificio de instalación, cubículos, rutas accesibles ni ubicación exacta del kiosco. Esta inspección no considera revisados ni necesarios los datos de personas que también aparecen en esa ficha.

## Cómo se usará para M1

1. Resolver el cuestionario sin asumir que las recomendaciones están aceptadas. El uso exclusivo de contenido público ya está autorizado.
2. Reintentar lectura verificable de fuentes prioritarias y registrar URL final, acceso, fecha, formato, condiciones de publicación y vigencia. Si persiste un fallo, conservar el pendiente; no sustituirlo con hechos inventados.
3. Elegir documentos pertinentes a las categorías acordadas, conservar procedencia y extraer solo contenido necesario. Leer PDFs completos cuando se usen, citando páginas y revisando tablas o imágenes cuando aporten información.
4. Versionar documentos y casos con referencias resolubles; distinguir ausencia de evidencia de respuesta negativa y señalar contradicciones reales en vez de fabricar hechos universitarios para pruebas.
5. Revisar manualmente antes de incorporar al corpus; aplicar posteriormente ingesta reproducible y evaluación. La lectura de una portada no acredita la validación de procesos, oferta, directorio ni operación offline.

Pendientes: contenido completo verificable de UPV/SIISU, fuentes vigentes de admisión, directorio, procesos y plano público; categorías acordadas, política de actualización y corpus final. No se descargaron adjuntos de cursos, listados de estudiantes, recursos autenticados o datos privados.
