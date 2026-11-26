# Personajes propios y voces del perfil local

Por solicitud del usuario del 2026-11-25 se conservan en esta rama nueve exportaciones propias de LivLiv y 20 modelos Piper (21 opciones de hablante). Los binarios `.livliv` y `.onnx` se almacenan con Git LFS. Las configuraciones JSON, catálogos y avisos publicados se guardan como texto. No se incluyen muestras de audio ni rutas personales del equipo.

## Obtener los archivos

Instala [Git LFS](https://git-lfs.com/) y ejecuta desde la raíz del repositorio, en la rama que contiene estos recursos:

```bash
git lfs install --local
git lfs pull --include="assets/presentation/**"
git lfs fsck
```

El conjunto ocupa aproximadamente 1.34 GB decimales. Sin Git LFS, los binarios pueden aparecer como pequeños archivos de texto que empiezan por `version https://git-lfs.github.com/spec/v1`; esos punteros no funcionan como modelos. Los ZIP generados por GitHub pueden contener punteros: utiliza un clon con Git LFS para recuperar los archivos completos.

Git LFS es almacenamiento para preparar el equipo, no un proveedor de voz: la síntesis sigue siendo local. El almacenamiento y las descargas consumen la cuota LFS del propietario del repositorio; no se ha cambiado ninguna configuración de facturación. [Condiciones de cuota de GitHub](https://docs.github.com/en/billing/concepts/product-billing/git-lfs).

## Configuración y procedencia

- [Perfil Windows](../../config/characters-voices.windows.example.json): usa estas rutas para los nueve personajes propios y todas las voces. Conserva las asociaciones Jaguar chibi/Gevy, Jaguar UPV/Sharvard masculina, Mika Turing/Cortana y Panterita/Sharvard femenina.
- [Catálogo de avatares](avatars/catalog.json): nombres, hashes y metadatos de las exportaciones. Los paquetes se conservan sin redibujar ni eliminar su marca.
- [Inventario de voces](../../config/piperhub-voices.json): destinos, URLs de origen fijadas a un commit, SHA-256 y etiqueta de licencia del catálogo. Los archivos `notice-*` conservan los avisos disponibles en los repositorios de origen.
- [Preparación del kiosco](../../docs/operations/local-kiosk.md#perfil-de-personajes-y-voces-del-2026-11-23): dependencias del reproductor y Piper, descarga de los ocho personajes de muestra y aplicación del perfil sin sustituir los ajustes de conocimiento o del LLM.

Los ocho personajes de muestra de LivLiv no están incluidos aquí. Se obtienen del origen oficial con `scripts/prepare_presentation.py`: su [licencia](https://github.com/livliv-dev/player/blob/v0.5.1/characters/LICENSE.md) restringe la distribución separada y permite distribuirlos con el repositorio de LivLiv Player/Stage o un fork, que este proyecto no es.

Las condiciones de los pesos y personajes son independientes de las del código. `license_catalog` transcribe la ficha de PiperHub y no sustituye la licencia del autor; algunas voces no indican una licencia y los dos modelos Miro declaran CC BY-NC-ND 4.0. Las exportaciones LivLiv conservan sus condiciones y marca originales, incluidas restricciones del plan gratuito sobre usos para organizaciones. El respaldo solicitado en este repositorio privado no acredita autorización para explotación institucional, distribución pública o sublicencia de los archivos.
