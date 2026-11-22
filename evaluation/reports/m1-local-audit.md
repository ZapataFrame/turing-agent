# M1 — Contraste de fuentes y preparación para revisión

Contraste técnico del 2026-11-20 a cargo de Codex. Revisión humana del corpus pendiente, con responsable humano por designar en la integración. El registro de decisiones sigue vacío.

| Área | Evidencia contrastada | Pendiente |
| --- | --- | --- |
| Carreras | Boletín estatal del ciclo 2025–2026 y listado de oferta capturado en la entrega previa. Las denominaciones y los periodos se atribuyen a cada fuente. | Confirmar actualidad de la oferta y evitar convertir diferencias de periodo o alcance en contradicciones. |
| Admisión | Lectura de los calendarios de los PDF 2024 y 2025 y del boletín estatal del examen 2025. Los requisitos históricos para entregar documentación se atribuyen a Servicios Escolares. | Ratificar los datos de la captura 2026 y condiciones de cualquier convocatoria posterior. Revisar la [estimación en borrador](../../docs/research/m1-admission-history.md). |
| Directorio | Contacto institucional y dirección de la ficha pública SIC corroborados en su HTML. Los dos contactos LCIA conservan la referencia de la captura anterior. | Volver a contrastar LCIA y confirmar actualidad cuando sea necesaria. |
| Plataformas | Portadas de Eclass y SIISU leídas sin cuenta. La finalidad de SIISU para solicitudes históricas también consta en las convocatorias. | Procedimientos internos fuera del alcance público. |
| Ubicación | Ficha SIC y domicilio que figura en ambas convocatorias. Enlace de ubicación general con apertura voluntaria. | Plano interior, ubicación del kiosco y rutas requieren evidencia adicional. El plano interior queda fuera del alcance inicial. |

La cobertura preparada incluye 10 documentos, 15 entidades, 5 relaciones y 22 casos. Desarrollo contiene 12 respuestas respaldadas, dos abstenciones y dos aclaraciones. Reserva contiene tres respuestas respaldadas y tres abstenciones, distribuidas entre las seis categorías. No se documentó contradicción real comparable. Para probar conflicto e inyección se requieren casos técnicos aislados.

Pasaron la validación local de 9 esquemas contractuales, 31 ejemplos, identificadores, referencias, fechas, categorías y particiones. Se compararon los SHA-256 de los dos resúmenes nuevos obtenidos al leer los PDF originales. Las capturas anteriores exactas no estaban en el checkout. Cinco lecturas nuevas corroboran contenido en SIC, Eclass, SIISU y los dos boletines estatales; sus bytes corresponden a una nueva consulta. Oferta, Aspirantes y LCIA quedaron pendientes de contraste directo en esta sesión por tiempo de espera del dominio principal. El modo estricto rechazó los 10 documentos pendientes como se esperaba.

Los pendientes se resuelven en el [procedimiento de revisión](../../docs/architecture/m1-corpus-review.md). Cada persona que revise debe contrastar los pasajes con los originales y registrar su decisión sobre el digest vigente. La cola se genera con `scripts/corpus_review.py`.

En las entregas previas se comprobaron cuatro capturas, luego ocho al ampliar las fuentes a oferta, aspirantes, LCIA y SIISU. La ampliación resolvió la lectura directa al completar la cadena TLS sin desactivar la validación. Las PR #13 y #14 integraron los acuerdos de alcance y los contratos de M1. Las capturas siguientes se contrastan según su disponibilidad local.
