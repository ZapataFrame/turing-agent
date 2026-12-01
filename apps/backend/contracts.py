"""Strict JSON parsing and local HTTP contract validation."""

import json
from pathlib import Path
from urllib.parse import urldefrag

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "docs/architecture/contracts"


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Non-JSON numeric constant: {value}")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)


def deny_retrieval(uri):
    raise NoSuchResource(ref=uri)


def references(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ("$ref", "$dynamicRef"):
                yield item
            yield from references(item)
    elif isinstance(value, list):
        for item in value:
            yield from references(item)


def validators(paths):
    schemas = {path.name: read_json(path) for path in paths}
    if not schemas:
        raise ValueError("No schemas found")
    ids = [schema["$id"] for schema in schemas.values()]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate schema $id")
    registry = Registry(retrieve=deny_retrieval).with_resources(
        (schema["$id"], Resource.from_contents(schema)) for schema in schemas.values())
    checker = FormatChecker()
    for required in ("uri", "date-time", "date"):
        if required not in checker.checkers:
            raise ValueError(f"Missing format checker: {required}; use the locked kiosk environment")
    for name, schema in schemas.items():
        Draft202012Validator.check_schema(schema)
        for reference in references(schema):
            target, _ = urldefrag(reference)
            if target and target not in ids:
                raise ValueError(f"Unregistered schema reference in {name}: {reference}")
    return {name: Draft202012Validator(schema, registry=registry, format_checker=checker)
            for name, schema in schemas.items()}


def errors_for(validator, instance):
    return sorted(validator.iter_errors(instance), key=lambda e: str(list(e.absolute_path)))
