"""Verify the HTTP schemas against the versioned positive and negative examples."""

import unittest

from apps.backend.contracts import CONTRACTS, errors_for, read_json, validators


class ContractTests(unittest.TestCase):
    def test_examples_match_the_local_schemas(self):
        schemas = validators(sorted(CONTRACTS.glob("*.schema.json")))
        cases = read_json(CONTRACTS / "examples/contract-cases.json")
        ids = set()
        coverage = set()
        for case in cases:
            with self.subTest(case=case["case_id"]):
                self.assertNotIn(case["case_id"], ids)
                ids.add(case["case_id"])
                self.assertIs(type(case["valid"]), bool)
                name = case["schema_file"]
                errors = errors_for(schemas[name], case["payload"])
                self.assertEqual(not errors, case["valid"], [error.message for error in errors])
                coverage.add((name, case["valid"]))
        self.assertTrue({
            (name, valid) for name in schemas if name != "common.schema.json" for valid in (True, False)
        } <= coverage)
