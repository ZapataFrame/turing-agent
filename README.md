![Kiosco UPV](docs/media/readme/header.svg)

<div align="center">

# Kiosco UPV

Un asistente virtual para preguntar sobre la UPV, consultar documentos y escuchar respuestas con personajes animados.

[![Instalación](https://img.shields.io/badge/Instalaci%C3%B3n-610E61?style=for-the-badge&logo=gnubash&logoColor=white)](#instalar-desde-cero) [![Personajes](https://custom-icon-badges.demolab.com/badge/Personajes-824A91?style=for-the-badge&logo=people&logoColor=white)](#personajes) [![Capturas](https://custom-icon-badges.demolab.com/badge/Capturas-4B1753?style=for-the-badge&logo=image&logoColor=white)](#en-pantalla) [![Documentación](https://img.shields.io/badge/Documentaci%C3%B3n-7F438C?style=for-the-badge&logo=readthedocs&logoColor=white)](docs/operations/installation.md)

</div>

<a id="personajes"></a>

## <picture><source media="(max-width: 600px)" srcset="docs/media/readme/characters-small.svg"><img src="docs/media/readme/characters.svg" alt="Personajes" width="1280"></picture>

<table>
<tr><th align="center">Jaguar chibi</th><th align="center">Mika Turing</th></tr>
<tr>
<td align="center"><img src="docs/media/characters/jaguar-chibi.webp" alt="Jaguar chibi" width="300"></td>
<td align="center"><img src="docs/media/characters/mika-turing.webp" alt="Mika Turing" width="300"></td>
</tr>
<tr>
<td align="center">Cercano y juguetón.<br>Una consulta, paso a paso.</td>
<td align="center">Orgullosa y expresiva.<br>Un favor real, con fuentes.</td>
</tr>
</table>

También puedes elegir a **Jaguar UPV** o **Panterita**.

<a id="en-pantalla"></a>

## <picture><source media="(max-width: 600px)" srcset="docs/media/readme/screenshots-small.svg"><img src="docs/media/readme/screenshots.svg" alt="Capturas de pantalla" width="1280"></picture>

| Jaguar chibi | Mika Turing |
|---|---|
| [![Jaguar chibi en el kiosco](docs/media/kiosk-desktop.png)](docs/media/kiosk-desktop.png) | [![Mika Turing en el kiosco](docs/media/kiosk-mika.png)](docs/media/kiosk-mika.png) |

Pregunta por escrito, revisa las fuentes, copia o escucha la respuesta. Puedes silenciar la voz, detener una lectura o comenzar una nueva consulta.

<a id="instalar-desde-cero"></a>

## <picture><source media="(max-width: 600px)" srcset="docs/media/readme/installation-small.svg"><img src="docs/media/readme/installation.svg" alt="Instalación" width="1280"></picture>

### 1. Instalar

En Linux, con Git instalado, abre una terminal y ejecuta:

```bash
git clone https://github.com/ZapataFrame/turing-agent.git
cd turing-agent
./setup-kiosk.sh --system
```

La primera vez necesitas Internet para descargar los programas, modelos y voces. El instalador puede pedir la contraseña de tu equipo.

### 2. Abrir el kiosco

```bash
./start-kiosk.sh --set-admin-password
```

Crea la contraseña de administración y abre [el kiosco](http://127.0.0.1:8765/). Las siguientes veces solo necesitas:

```bash
./start-kiosk.sh
```

### 3. Agregar tus documentos

Entra a [la administración](http://127.0.0.1:8765/admin/) con tu contraseña y carga los PDF públicos que quieras consultar. Cuando termine su procesamiento, vuelve al kiosco y haz una pregunta.

<details>
<summary><strong>Instalar en Windows</strong></summary>

Prepara los programas indicados en la [guía de instalación](docs/operations/installation.md#windows). Después, desde la carpeta del proyecto en PowerShell:

```powershell
.\setup-kiosk.ps1
.\start-kiosk.ps1 --set-admin-password
```

Para volver a abrirlo, ejecuta `./start-kiosk.ps1`.

</details>

Si ya tienes configurada la contraseña, inicia sin `--set-admin-password`. Para revisar la instalación o preparar los documentos de ejemplo, consulta la [guía de instalación](docs/operations/installation.md).

<a id="cómo-funciona"></a>

## <picture><source media="(max-width: 600px)" srcset="docs/media/readme/architecture-small.svg"><img src="docs/media/readme/architecture.svg" alt="Cómo funciona" width="1280"></picture>

[![Arquitectura del kiosco: consulta, administración PDF, modelos locales y presentación](docs/media/kiosk-architecture.svg)](docs/media/kiosk-architecture.svg)

1. **Prepara los documentos.** Docling extrae texto y tablas; Tesseract reconoce las páginas escaneadas. Qwen3 Embedding convierte los fragmentos en vectores y SQLite conserva el catálogo y el índice de búsqueda.
2. **Resuelve la consulta.** El servidor combina búsqueda por palabras y similitud de vectores. Lee campos documentados o usa Phi-4 Mini, mediante Ollama, para seleccionar pasajes; después valida las citas.
3. **Presenta la respuesta.** El navegador muestra el texto y sus fuentes. Kokoro ONNX genera la voz en memoria y LivLiv anima al personaje.

Tavily permite consultar páginas públicas cuando falta información en los PDF y la búsqueda web está activada. [Ver el flujo técnico](docs/architecture/unified-knowledge-workflow.md).
