"""Validate M1 artifacts locally. Does not run a backend, RAG, or voice service."""

import argparse
import hashlib
import json
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urldefrag

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource

if __package__:
    from .corpus_review import audit_reviews
else:
    from corpus_review import audit_reviews

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "docs/architecture/contracts"
PUBLIC = ROOT / "evaluation/datasets/public"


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
            raise ValueError(f"Missing format checker: {required}; use the locked tools environment")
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


def check_contracts():
    checked = validators(sorted(CONTRACTS.glob("*.schema.json")))
    cases = read_json(CONTRACTS / "examples/contract-cases.json")
    if not isinstance(cases, list) or not cases:
        raise ValueError("Contract cases must be a nonempty list")
    case_ids, coverage = set(), set()
    for case in cases:
        case_id = case["case_id"]
        if case_id in case_ids:
            raise ValueError(f"Duplicate case_id: {case_id}")
        case_ids.add(case_id)
        expected = case["valid"]
        if type(expected) is not bool:
            raise ValueError(f"{case_id}: valid must be boolean")
        name = case["schema_file"]
        if name not in checked:
            raise ValueError(f"{case_id}: unknown schema {name}")
        errors = errors_for(checked[name], case["payload"])
        if (not errors) != expected:
            details = "; ".join(e.message for e in errors[:3]) or "unexpected acceptance"
            raise ValueError(f"{case_id}: {details}")
        coverage.add((name, expected))
    for name in checked:
        if name == "common.schema.json":
            continue
        for expected in (True, False):
            if (name, expected) not in coverage:
                raise ValueError(f"Missing {'positive' if expected else 'negative'} case: {name}")
    print(f"Contracts: {len(checked)} schemas; {len(cases)} positive/negative cases passed")


def check_source_catalog(documents, root=ROOT):
    catalog = read_json(root / "config/sources.json")
    validator = validators([root / "config/sources.schema.json"])["sources.schema.json"]
    errors = errors_for(validator, catalog)
    if errors:
        raise ValueError(f"Source catalog: {errors[0].message}")
    source_ids, urls, covered = set(), set(), set()
    for source in catalog["sources"]:
        if source["source_id"] in source_ids or source["source_url"] in urls:
            raise ValueError("Duplicate source identifier or URL")
        source_ids.add(source["source_id"])
        urls.add(source["source_url"])
        status = source["status"]
        document_ids = source["document_ids"]
        if status == "captured_review_pending" and not document_ids:
            raise ValueError("Captured source requires documents")
        if status != "captured_review_pending" and document_ids:
            raise ValueError(f"{source['source_id']}: {status} source cannot list documents")
        for document_id in document_ids:
            if document_id not in documents or document_id in covered:
                raise ValueError(f"Unknown or duplicated source document: {document_id}")
            document = documents[document_id]
            if document["source_url"] != source["source_url"] or document["publisher"] != source["publisher"]:
                raise ValueError(f"{document_id}: source URL/publisher mismatch")
            covered.add(document_id)
    if covered != set(documents):
        raise ValueError("Every document needs a matching source-catalog entry")
    return len(catalog["sources"])


def check_evidence(label, references, documents):
    for ref in references:
        document = documents.get(ref["document_id"])
        if document is None:
            raise ValueError(f"{label}: unresolved document reference")
        if document["version"] != ref["document_version"]:
            raise ValueError(f"{label}: evidence version mismatch")


RELATION_TYPES = {
    "uses_platform": ("admission_process", "public_platform"),
    "teaches_in": ("staff_member", "academic_program"),
    "located_in": ("university_service", "building"),
    "part_of_campus": ("building", "campus"),
}


def check_entities(data, documents, validator):
    errors = errors_for(validator, data)
    if errors:
        raise ValueError(f"Invalid entities: {errors[0].message}")
    entities = {}
    for entity in data["entities"]:
        key = entity["entity_id"]
        if key in entities:
            raise ValueError(f"Duplicate entity_id: {key}")
        entities[key] = entity["entity_type"]
        check_evidence(key, entity["evidence"], documents)
    relations = set()
    for relation in data.get("relations", []):
        kind = relation["type"]
        origin, destination = relation["from_entity_id"], relation["to_entity_id"]
        key = (kind, origin, destination)
        if key in relations:
            raise ValueError(f"Duplicate relation: {key}")
        if origin not in entities or destination not in entities:
            raise ValueError(f"Unresolved relation: {key}")
        if (entities[origin], entities[destination]) != RELATION_TYPES[kind]:
            raise ValueError(f"Wrong entity types for relation: {key}")
        check_evidence(key, relation["evidence"], documents)
        relations.add(key)
    return len(entities), len(relations)


def check_document_dates(document):
    consultation_day = datetime.fromisoformat(document["retrieved_at"]).date()
    published = document["published_at"]
    updated = document.get("source_updated_at")
    if any(day and date.fromisoformat(day) > consultation_day for day in (published, updated)):
        raise ValueError(f"{document['document_id']}: source date after consultation")
    if published and updated and updated < published:
        raise ValueError(f"{document['document_id']}: update predates publication")
    validity = document["validity"]
    if validity["status"] == "historical" and not (validity["applicable_period"] or "").strip():
        raise ValueError(f"{document['document_id']}: historical document without a period")


def check_public(check_captures, require_reviewed=False, capture_ids=()):
    checked = validators(sorted(PUBLIC.glob("*.schema.json")))
    document_paths = sorted((PUBLIC / "documents").glob("*.json"))
    if not document_paths:
        raise ValueError("No public documents found")
    documents, captures = {}, 0
    for path in document_paths:
        document = read_json(path)
        errors = errors_for(checked["document.schema.json"], document)
        if errors:
            raise ValueError(f"{path.name}: {errors[0].message}")
        key = document["document_id"]
        if key in documents:
            raise ValueError(f"Duplicate document_id: {key}")
        if len(document["content"].split()) > 150:
            raise ValueError(f"{key}: selected summary exceeds 150 words")
        check_document_dates(document)
        documents[key] = document
        if check_captures or key in capture_ids:
            capture = (ROOT / document["provenance"]["capture_path"]).resolve()
            capture.relative_to((ROOT / "runtime/sources").resolve())
            with capture.open("rb") as source:
                digest = hashlib.file_digest(source, "sha256").hexdigest()
            if digest != document["provenance"]["sha256"]:
                raise ValueError(f"{key}: capture hash mismatch")
            captures += 1
    missing_captures = set(capture_ids) - documents.keys()
    if missing_captures:
        raise ValueError(f"Unknown document for capture: {', '.join(sorted(missing_captures))}")
    entities = read_json(PUBLIC / "entities.json")
    entity_count, relation_count = check_entities(entities, documents, checked["entities.schema.json"])
    case_ids, questions, categories = set(), set(), set()
    case_total = 0
    for partition in ("development", "reserved"):
        path = PUBLIC / f"{partition}.jsonl"
        partition_count = 0
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                raise ValueError(f"{path.name}:{line_no}: empty JSONL line")
            case = json.loads(line, object_pairs_hook=unique_object, parse_constant=reject_constant)
            errors = errors_for(checked["case.schema.json"], case)
            if errors:
                raise ValueError(f"{path.name}:{line_no}: {errors[0].message}")
            if case["case_id"] in case_ids or case["partition"] != partition:
                raise ValueError(f"{path.name}:{line_no}: duplicate case or partition mismatch")
            case_ids.add(case["case_id"])
            question = " ".join(unicodedata.normalize("NFKC", case["question"]).casefold().split())
            if not question or question in questions:
                raise ValueError(f"{path.name}:{line_no}: blank or repeated question")
            questions.add(question)
            categories.add(case["category"])
            for reference in case["expected_document_ids"]:
                if reference not in documents:
                    raise ValueError(f"{case['case_id']}: unresolved expected document")
            case_total += 1
            partition_count += 1
        if not partition_count:
            raise ValueError(f"{path.name}: partition must contain at least one case")
    missing_categories = set(checked["case.schema.json"].schema["properties"]["category"]["enum"]) - categories
    if missing_categories:
        raise ValueError(f"Missing case categories: {', '.join(sorted(missing_categories))}")
    source_count = check_source_catalog(documents)
    review = audit_reviews(read_json(PUBLIC / "reviews.json"), documents.values(),
                           require_reviewed=require_reviewed,
                           schema_path=ROOT / "config/corpus-review.schema.json")
    print(f"Source catalog: {source_count} entries; review records: {len(review['approved'])} approved, {len(review['pending'])} pending, {len(review['rejected'])} rejected")
    print(f"Public artifacts: {len(documents)} documents; {entity_count} entities; {relation_count} relations; {case_total} cases checked")
    print(f"Captures checked: {captures}; no website, RAG or answer model was executed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contracts-only", action="store_true")
    capture = parser.add_mutually_exclusive_group()
    capture.add_argument("--check-captures", action="store_true")
    capture.add_argument("--check-capture", action="append", default=[], metavar="DOCUMENT_ID",
                         help="Check a particular local capture; repeat to select several")
    parser.add_argument("--require-reviewed", action="store_true",
                        help="Require matching review records and reviewed document markers")
    args = parser.parse_args()
    if args.contracts_only and (args.require_reviewed or args.check_capture or args.check_captures):
        parser.error("--contracts-only cannot be combined with document checks")
    check_contracts()
    if not args.contracts_only:
        check_public(args.check_captures, args.require_reviewed, args.check_capture)
    print("M1 artifact checks passed; human review and product behavior remain separate")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Artifact validation failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
