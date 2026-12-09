import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import schema_guard  # noqa: E402


class ValidateTests(unittest.TestCase):
    def test_valid_sample(self) -> None:
        schema = schema_guard.load_json(ROOT / "samples" / "ncr.schema.json")
        data = schema_guard.load_json(ROOT / "samples" / "ncr.valid.json")
        schema_guard.validate(data, schema)

    def test_invalid_enum(self) -> None:
        schema = schema_guard.load_json(ROOT / "samples" / "ncr.schema.json")
        data = schema_guard.load_json(ROOT / "samples" / "ncr.invalid.json")
        with self.assertRaises(schema_guard.SchemaError) as ctx:
            schema_guard.validate(data, schema)
        self.assertIn("enum", str(ctx.exception))

    def test_missing_required(self) -> None:
        schema = {"type": "object", "required": ["title"], "properties": {"title": {"type": "string"}}}
        with self.assertRaisesRegex(schema_guard.SchemaError, "missing required"):
            schema_guard.validate({}, schema)

    def test_cli_valid(self) -> None:
        code = schema_guard.main(
            [
                "--schema",
                str(ROOT / "samples" / "ncr.schema.json"),
                "--data",
                str(ROOT / "samples" / "ncr.valid.json"),
            ]
        )
        self.assertEqual(code, 0)

    def test_cli_invalid(self) -> None:
        code = schema_guard.main(
            [
                "--schema",
                str(ROOT / "samples" / "ncr.schema.json"),
                "--data",
                str(ROOT / "samples" / "ncr.invalid.json"),
            ]
        )
        self.assertEqual(code, 1)

    def test_cli_missing_file_exit_2(self) -> None:
        code = schema_guard.main(
            [
                "--schema",
                str(ROOT / "samples" / "missing.schema.json"),
                "--data",
                str(ROOT / "samples" / "ncr.valid.json"),
            ]
        )
        self.assertEqual(code, 2)

    def test_bad_json_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            with self.assertRaises(ValueError):
                schema_guard.load_json(bad)

    def test_array_items(self) -> None:
        schema = {
            "type": "array",
            "items": {"type": "integer"},
        }
        schema_guard.validate([1, 2, 3], schema)
        with self.assertRaises(schema_guard.SchemaError):
            schema_guard.validate([1, "x"], schema)

    def test_integer_accepted_as_number(self) -> None:
        schema = {"type": "number"}
        schema_guard.validate(3, schema)
        schema_guard.validate(3.5, schema)

    def test_min_max_length(self) -> None:
        schema = {"type": "string", "minLength": 2, "maxLength": 4}
        schema_guard.validate("ab", schema)
        schema_guard.validate("abcd", schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "minLength"):
            schema_guard.validate("a", schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "maxLength"):
            schema_guard.validate("abcde", schema)

    def test_minimum_maximum(self) -> None:
        schema = {"type": "number", "minimum": 1, "maximum": 10}
        schema_guard.validate(1, schema)
        schema_guard.validate(10.0, schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "minimum"):
            schema_guard.validate(0.5, schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "maximum"):
            schema_guard.validate(11, schema)

    def test_nested_path_and_bool_enum(self) -> None:
        schema = {
            "type": "object",
            "properties": {
                "flag": {"type": "boolean", "enum": [True]},
                "nested": {"type": "object", "properties": {"n": {"type": "integer", "minimum": 0}}},
            },
        }
        schema_guard.validate({"flag": True, "nested": {"n": 1}}, schema)
        with self.assertRaises(schema_guard.SchemaError) as ctx:
            schema_guard.validate({"flag": 1}, schema)
        self.assertIn("$.flag", str(ctx.exception))
        with self.assertRaises(schema_guard.SchemaError) as ctx:
            schema_guard.validate({"nested": {"n": -1}}, schema)
        self.assertIn("$.nested.n", str(ctx.exception))

    def test_schema_root_must_be_object(self) -> None:
        with self.assertRaisesRegex(schema_guard.SchemaError, "schema must be an object"):
            schema_guard.validate({}, ["not", "a", "schema"])

    def test_min_max_items(self) -> None:
        schema = {"type": "array", "minItems": 1, "maxItems": 2, "items": {"type": "integer"}}
        schema_guard.validate([1], schema)
        schema_guard.validate([1, 2], schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "minItems"):
            schema_guard.validate([], schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "maxItems"):
            schema_guard.validate([1, 2, 3], schema)

    def test_min_max_properties_and_additional(self) -> None:
        schema = {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "minProperties": 1,
            "maxProperties": 2,
            "additionalProperties": False,
        }
        schema_guard.validate({"id": "a"}, schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "minProperties"):
            schema_guard.validate({}, schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "unexpected property"):
            schema_guard.validate({"id": "a", "extra": 1}, schema)

        typed = {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "additionalProperties": {"type": "integer"},
        }
        schema_guard.validate({"id": "a", "n": 3}, typed)
        with self.assertRaises(schema_guard.SchemaError) as ctx:
            schema_guard.validate({"id": "a", "n": "x"}, typed)
        self.assertIn("$.n", str(ctx.exception))

    def test_malformed_collection_keywords(self) -> None:
        with self.assertRaisesRegex(schema_guard.SchemaError, "minItems must be an integer"):
            schema_guard.validate([], {"type": "array", "minItems": "nope"})
        with self.assertRaisesRegex(schema_guard.SchemaError, "additionalProperties must be"):
            schema_guard.validate({}, {"type": "object", "additionalProperties": "nope"})

    def test_const_and_pattern(self) -> None:
        schema_guard.validate("NCR-42", {"type": "string", "const": "NCR-42", "pattern": r"^NCR-\d+$"})
        with self.assertRaisesRegex(schema_guard.SchemaError, "const"):
            schema_guard.validate("NCR-7", {"const": "NCR-42"})
        with self.assertRaisesRegex(schema_guard.SchemaError, "pattern"):
            schema_guard.validate("BAD", {"type": "string", "pattern": r"^NCR-\d+$"})
        with self.assertRaisesRegex(schema_guard.SchemaError, "invalid pattern"):
            schema_guard.validate("x", {"type": "string", "pattern": "("})
        with self.assertRaisesRegex(schema_guard.SchemaError, "pattern must be a string"):
            schema_guard.validate("x", {"type": "string", "pattern": 12})

    def test_exclusive_bounds(self) -> None:
        schema = {"type": "number", "exclusiveMinimum": 0, "exclusiveMaximum": 10}
        schema_guard.validate(0.1, schema)
        schema_guard.validate(9.9, schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "exclusiveMinimum"):
            schema_guard.validate(0, schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "exclusiveMaximum"):
            schema_guard.validate(10, schema)

    def test_unique_items(self) -> None:
        schema = {"type": "array", "uniqueItems": True, "items": {"type": "integer"}}
        schema_guard.validate([1, 2, 3], schema)
        with self.assertRaisesRegex(schema_guard.SchemaError, "not unique"):
            schema_guard.validate([1, 2, 1], schema)
        # JSON-aware: True and 1 are distinct
        schema_guard.validate([True, 1], {"uniqueItems": True})


if __name__ == "__main__":
    unittest.main()
