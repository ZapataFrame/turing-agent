"""Ensayo documental M1-R2; biblioteca estándar, sin corpus final ni aplicación.

Probado con CPython 3.14.9. No elige el runtime del producto (pendiente de M2).
Ejecutar desde la raíz: python docs/research/experiments/compare_m1_formats.py
"""

import json
import platform


def main():
    # Ejemplo didáctico sintético, nunca información institucional.
    document = {
        "document_id": "demo-format-library",
        "title": "Biblioteca de demostración",
        "version": "1.0",
        "source_type": "synthetic",
        "provenance": "Ejemplo inventado para comparar formatos en M1-R2",
        "content": 'Edificio Ceiba.\nPreguntar por "biblioteca". Texto con ñ y á.',
    }
    encoded = json.dumps(document, ensure_ascii=False, indent=2)
    # Alternativa editorial definida solo para el ensayo: cabecera JSON + cuerpo.
    # No representa YAML front matter ni un parser general de Markdown.
    metadata = {k: v for k, v in document.items() if k != "content"}
    markdown = "```json\n" + json.dumps(metadata, ensure_ascii=False, indent=2)
    markdown += "\n```\n\n" + document["content"]
    header, body = markdown.removeprefix("```json\n").split("\n```\n\n", 1)
    recovered = {**json.loads(header), "content": body}
    assert json.loads(encoded) == document == recovered
    print("Runtime:", platform.python_implementation(), platform.python_version())
    print("JSON y Markdown con cabecera JSON: mismo contenido recuperado (1 documento).")

    cases = [
        {"case_id": "demo-answer", "question": "¿Dónde está la biblioteca?", "expected_document_ids": [document["document_id"]]},
        {"case_id": "demo-missing", "question": "Pregunta en dos líneas\ncon acentos", "expected_document_ids": []},
    ]
    array = json.dumps(cases, ensure_ascii=False, indent=2)
    lines = "\n".join(json.dumps(c, ensure_ascii=False) for c in cases) + "\n"
    assert json.loads(array) == [json.loads(line) for line in lines.splitlines()] == cases
    print("Array JSON y JSONL: 2 casos equivalentes; salto en pregunta escapado.")

    missing_metadata = {k: v for k, v in document.items() if k != "source_type"}
    assert "source_type" not in json.loads(json.dumps(missing_metadata))
    print("JSON sintáctico acepta documento sin source_type: requiere esquema adicional.")
    invalid_reference = {"case_id": "demo-dangling", "expected_document_ids": ["missing-document"]}
    decoded = json.loads(json.dumps(invalid_reference))
    assert decoded["expected_document_ids"][0] != document["document_id"]
    print("JSON sintáctico acepta referencia inexistente: requiere validación entre registros.")
    print("Sin mediciones de rendimiento, validación JSON Schema ni ejecución de RAG.")


if __name__ == "__main__":
    main()
