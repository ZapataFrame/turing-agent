"""Audit recorded review decisions without creating approvals or activating data."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]


class ReviewError(ValueError):
    """The review record is inconsistent or cannot authorize the requested state."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ReviewError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value):
    raise ReviewError(f"Non-JSON numeric constant: {value}")


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object,
                      parse_constant=_reject_constant)


def document_digest(document):
    """Project-specific canonical digest; only root review_status is excluded."""
    if not isinstance(document, dict):
        raise ReviewError("A document must be a JSON object")
    content = {key: value for key, value in document.items() if key != "review_status"}
    try:
        encoded = json.dumps(content, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ReviewError(f"Document cannot be canonically serialized: {exc}") from exc
    return hashlib.sha256(encoded).hexdigest()


def _validate_manifest(manifest, schema_path):
    schema = _read_json(Path(schema_path))
    # This schema is deliberately self-contained: reviewing never fetches schemas.
    def has_reference(value):
        if isinstance(value, dict):
            return any(key in ("$ref", "$dynamicRef") or has_reference(item)
                       for key, item in value.items())
        if isinstance(value, list):
            return any(has_reference(item) for item in value)
        return False

    if has_reference(schema):
        raise ReviewError("Review schema must be self-contained; remote resolution is forbidden")
    Draft202012Validator.check_schema(schema)
    checker = FormatChecker()
    if "date-time" not in checker.checkers:
        raise ReviewError("Missing date-time checker; use the locked artifact tools environment")
    validator = Draft202012Validator(schema, format_checker=checker)
    errors = sorted(validator.iter_errors(manifest), key=lambda e: str(list(e.absolute_path)))
    if errors:
        error = errors[0]
        path = "/".join(map(str, error.absolute_path)) or "<root>"
        raise ReviewError(f"Invalid review manifest at {path}: {error.message}")


def audit_reviews(manifest, documents, *, require_reviewed=False, schema_path=None):
    """Return an audit summary or raise ReviewError; never modify either input.

    An approval is only a recorded assertion from the maintenance workflow.
    It is not evidence that this process authenticated the reviewer.
    """
    _validate_manifest(manifest, schema_path or ROOT / "config/corpus-review.schema.json")
    indexed = {}
    for document in documents:
        if not isinstance(document, dict):
            raise ReviewError("Every document must be a JSON object")
        document_id = document.get("document_id")
        version = document.get("version")
        if not isinstance(document_id, str) or not document_id.strip():
            raise ReviewError("Every document needs a nonempty document_id")
        if document_id in indexed:
            raise ReviewError(f"Duplicate corpus document: {document_id}")
        if not isinstance(version, str) or not version.strip():
            raise ReviewError(f"{document_id}: missing document version")
        if document.get("review_status") not in ("review_pending", "reviewed"):
            raise ReviewError(f"{document_id}: invalid review_status")
        indexed[document_id] = document
    if not indexed:
        raise ReviewError("The corpus must contain at least one document")

    decisions = {}
    for entry in manifest["decisions"]:
        document_id = entry["document_id"]
        if document_id in decisions:
            raise ReviewError(f"Duplicate review decision: {document_id}")
        if document_id not in indexed:
            raise ReviewError(f"Unknown document in review manifest: {document_id}")
        document = indexed[document_id]
        if entry["document_version"] != document["version"]:
            raise ReviewError(f"{document_id}: stale review version")
        if entry["document_digest"] != document_digest(document):
            raise ReviewError(f"{document_id}: stale review digest")
        decisions[document_id] = entry

    approved, pending, rejected = [], [], []
    for document_id, document in indexed.items():
        decision = decisions.get(document_id)
        matching_approval = decision is not None and decision["decision"] == "approved"
        if document["review_status"] == "reviewed" and not matching_approval:
            raise ReviewError(f"{document_id}: reviewed status lacks a matching approval")
        if document["review_status"] == "reviewed":
            approved.append(document_id)
        elif decision is not None and decision["decision"] == "rejected":
            rejected.append(document_id)
        else:
            # Even a matching approved assertion does not silently change the status.
            pending.append(document_id)
    if require_reviewed and (pending or rejected):
        remaining = ", ".join(sorted(pending + rejected))
        raise ReviewError(f"Corpus is not fully reviewed: {remaining}")
    return {
        "documents": len(indexed),
        "approved": sorted(approved),
        "pending": sorted(pending),
        "rejected": sorted(rejected),
        "review_records_complete": not pending and not rejected,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root")
    parser.add_argument("--reviews", type=Path, help="Manifest path, relative to --root or absolute")
    parser.add_argument("--require-reviewed", action="store_true",
                        help="Fail unless every document has reviewed status and matching approval")
    args = parser.parse_args()
    root = args.root.resolve()
    reviews = args.reviews or Path("evaluation/datasets/public/reviews.json")
    if not reviews.is_absolute():
        reviews = root / reviews
    documents = [_read_json(path) for path in sorted(
        (root / "evaluation/datasets/public/documents").glob("*.json"))]
    result = audit_reviews(_read_json(reviews), documents,
                           require_reviewed=args.require_reviewed,
                           schema_path=root / "config/corpus-review.schema.json")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    print("Review record checked; no approval was created and no corpus was activated")


if __name__ == "__main__":
    try:
        main()
    except (ReviewError, OSError, json.JSONDecodeError) as exc:
        print(f"Corpus review check failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
