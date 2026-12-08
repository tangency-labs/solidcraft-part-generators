"""The runtime's supported JSON-Schema subset and diagnostic paths."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime.schema import validate


class Schemas(unittest.TestCase):
    def test_empty_schema_and_empty_values(self):
        for value in [None, {}, [], "", 0, False]:
            with self.subTest(value=value):
                self.assertEqual(validate(value, {}), [])

    def test_types(self):
        for kind, valid, invalid, actual in [
            ("object", {}, [], "list"), ("array", [], {}, "dict"),
            ("string", "", 1, "int"), ("integer", 1, True, "bool"),
            ("number", 1.5, False, "bool"), ("boolean", True, 1, "int")]:
            with self.subTest(kind=kind):
                self.assertEqual(validate(valid, {"type": kind}), [])
                self.assertEqual(validate(invalid, {"type": kind}),
                                 [f"$: expected {kind}, got {actual}"])

    def test_required_unknown_and_nested_fields(self):
        schema = {"type": "object", "required": ["code"],
                  "properties": {"size": {"type": "integer"}},
                  "additionalProperties": False}
        self.assertEqual(validate({"size": "12", "extra": 1}, schema),
                         ["$: missing code", "$.size: expected integer, got str",
                          "$: unknown field extra"])

    def test_string_constraints(self):
        schema = {"pattern": "^[A-Z]+$", "minLength": 2, "maxLength": 3}
        self.assertEqual(validate("", schema),
                         ["$: '' does not match ^[A-Z]+$", "$: shorter than 2"])
        self.assertEqual(validate("AB", schema), [])
        self.assertEqual(validate("ABCD", schema), ["$: longer than 3"])
        self.assertEqual(validate("xABx", {"pattern": "AB"}), [])

    def test_numeric_boundaries(self):
        schema = {"minimum": 2, "maximum": 4}
        for value in (2, 3, 4):
            self.assertEqual(validate(value, schema), [])
        self.assertEqual(validate(1, schema), ["$: 1 below 2"])
        self.assertEqual(validate(5, schema), ["$: 5 above 4"])

    def test_array_constraints_and_item_paths(self):
        schema = {"minItems": 1, "maxItems": 2, "uniqueItems": True,
                  "items": {"type": "integer"}}
        self.assertEqual(validate([], schema), ["$: fewer than 1 items"])
        self.assertEqual(validate([1, 2], schema), [])
        self.assertEqual(validate([1, 1, "x"], schema),
                         ["$: more than 2 items", "$: items are not unique",
                          "$[2]: expected integer, got str"])

    def test_const_enum_and_ignored_format(self):
        self.assertEqual(validate("A", {"const": "B", "enum": ["B", "C"]}),
                         ["$: 'A' is not 'B'", "$: 'A' not one of ['B', 'C']"])
        self.assertEqual(validate("anything", {"format": "uri"}), [])

    def test_pattern_and_additional_properties(self):
        schema = {"patternProperties": {"^x": {"type": "integer"},
                                        "z$": {"minimum": 3}},
                  "additionalProperties": {"type": "string"},
                  "maxProperties": 1}
        self.assertEqual(validate({"xz": 2, "other": 7}, schema),
                         ["$: more than 1 properties", "$.xz: 2 below 3",
                          "$.other: expected string, got int"])

    def test_any_of(self):
        schema = {"anyOf": [{"type": "integer"}, {"type": "string"}]}
        self.assertEqual(validate(3, schema), [])
        self.assertEqual(validate("A", schema), [])
        self.assertEqual(validate([], schema, "part"),
                         ["part: matches none of the allowed shapes "
                          "(part: expected integer, got list; part: expected string, got list)"])


if __name__ == "__main__":
    unittest.main()
