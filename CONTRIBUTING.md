# Contribuir al kiosco UPV

Lee [AGENTS](AGENTS.md), [README](README.md) y [ROADMAP](ROADMAP.md). Comprueba el estado de Git y conserva los cambios existentes.

- `apps/` sirve kiosco, backend y portal. `ingestion/` gestiona extracción, almacenamiento e índice. `deploy/` supervisa el arranque.
- `assets/` contiene recursos de presentación y dependencias npm. `config/` contiene el ejemplo y la referencia del campus. `tools/` fija los entornos de ingesta y síntesis.
- `docs/rag-sources/` contiene el LaTeX y su control externo. `docs/architecture/contracts/` contiene esquemas y casos técnicos. Registra decisiones nuevas en `docs/decisions/`.
- `tests/` cubre unidades, HTTP y Chromium. `evaluation/` contiene los casos de conversación reproducibles contra un catálogo operativo seleccionado. Guarda resultados locales en `runtime/`.

## Verificación

Ejecuta las comprobaciones desde la raíz con uv 0.13.6 y CPython 3.14.9.

```bash
uv sync --locked
uv run --locked --offline python -m unittest discover -s tests/unit
uv run --locked --offline python -m unittest discover -s tests/integration
uv run --locked --offline python -c "import apps.backend.server, apps.knowledge_admin.server, deploy.run_kiosk, ingestion.pdf_rag_ingest"
git diff --check
```

La suite unitaria incluye los casos JSON Schema. Las pruebas HTTP usan puertos locales, catálogos PDF temporales, síntesis y modelos simulados y un proveedor web simulado. Para cambios de documentos, ejecuta también la compilación y el manifiesto descritos en la [guía manual](docs/operations/manual-installation.md#compilar-e-importar-el-corpus) y usa un catálogo aislado cuando importes para verificar.

Prepara Chromium y los activos LivLiv para ejecutar las pruebas de navegador.

```bash
npm ci --prefix tests/e2e --ignore-scripts --no-audit --no-fund
KIOSK_CHROMIUM=/ruta/a/chromium KIOSK_EXPECT_AVATAR=1 node tests/e2e/kiosk.mjs
KIOSK_CHROMIUM=/ruta/a/chromium node tests/e2e/knowledge_admin.mjs
```

Fija las variables con `$env:` en PowerShell. Con Chromium instalado por Playwright se puede omitir `KIOSK_CHROMIUM`. Las pruebas del kiosco simulan síntesis y generación y exigen los personajes reales con `KIOSK_EXPECT_AVATAR=1`. Los pantallazos quedan en `runtime/browser/`. La prueba administrativa usa el puerto 18767 por defecto, configurable mediante `KIOSK_ADMIN_TEST_PORT`.

Para evaluar con Phi-4 Mini y Qwen3 reales, prepara un catálogo en un directorio distinto, deja Ollama en loopback y ejecuta el evaluador.

```bash
uv run --locked --offline python -m evaluation.run_kiosk_conversation --root runtime/rag-evaluation --output runtime/conversation-evaluation.json
```

El ensayo comprueba estado, texto esperado y páginas o URLs citadas. `--case follow-up` filtra los seguimientos. Para usar el conjunto `evaluation/datasets/pdf-rag/kiosk-selector-regressions.json`, importa el Estatuto Orgánico con periodo `2013`, vigencia `historical` y procedencia registrada en ese catálogo. Pasa el JSON con `--cases`. [Estatuto Orgánico de 2013](https://po.tamaulipas.gob.mx/wp-content/uploads/2013/02/cxxxviii-25-260213F-ANEXO-POLIT%C3%89CNICA.pdf#page=3)

Registra comandos, corpus, versiones y resultados. La ejecución técnica y la aceptación humana o en Windows tienen criterios distintos.

## Controles del asistente

Las guías de trámites se comprueban con `uv run --locked --offline python -m unittest tests.unit.test_procedures tests.integration.test_assistant_policy`.
Con el corpus del prototipo activo, ejecuta `uv run --locked --offline python -m evaluation.run_procedure_checks` para los casos versionados de `evaluation/datasets/procedures.json`.
Este ensayo no usa web ni inferencia: comprueba recuperación documental y HTTP, admite avisos de cobertura parcial y guarda las respuestas en `runtime/procedure-evaluation/http.json`. No acredita vigencia institucional ni pasos ausentes del catálogo.

Los controles del asistente y su voz se verifican con datos técnicos y sin tráfico web real:

```bash
uv run --locked --offline python -m unittest tests.unit.test_assistant_policy tests.unit.test_social_conversation tests.integration.test_assistant_policy
KIOSK_CHROMIUM=/ruta/a/chromium node tests/e2e/assistant_policy.mjs
```

El conjunto versionado `evaluation/datasets/assistant-policy.json` no contiene conversaciones de visitantes. Revisar también exactitud de entidades, materias y vigencia con casos independientes. Las pruebas no acreditan evaluación clínica ni aceptación institucional; verificar los recursos de ayuda antes de instalar.

## Entregas

Usa Conventional Commits cuando se soliciten commits. Mantén secretos y artefactos generados fuera del cambio. Si cambias paquetes de avatares, conserva procedencia y licencias y comprueba `git lfs fsck`. La licencia general del proyecto sigue pendiente.

Al abrir una PR, solicita revisión a todos los humanos elegibles con permisos de revisión, excluyendo al autor y a bots. Comprueba que GitHub registró cada solicitud y documenta si alguna no pudo hacerse. Publica y fusiona dentro del alcance autorizado.

## Entrada por micrófono

La migración desde Cortana tiene pruebas de captura y teclado sin hardware, y HTTP con transcriptor simulado:

```bash
node --test tests/e2e/voice_input.test.mjs tests/e2e/voice_input_controls.test.mjs
uv run --locked --offline python -m unittest tests.integration.test_speech_input
KIOSK_CHROMIUM=/ruta/a/chromium node tests/e2e/speech_input.mjs
```

El navegador usa un dispositivo de audio sintético y un motor simulado: comprueba que se apagan las pistas, se conserva el borrador, se recupera una denegación y solo se consulta al enviar explícitamente. No abre el micrófono físico. El ensayo con Whisper real se hace con audio técnico sintético preparado explícitamente; las pruebas anteriores no acreditan precisión humana ni aceptación acústica.

La preferencia de confirmación de enlaces externos se verifica sin tráfico externo real:

```bash
KIOSK_CHROMIUM=/ruta/a/chromium node tests/e2e/external_link_session.mjs
```
