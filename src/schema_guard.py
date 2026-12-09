#!/usr/bin/env python3
"""Validate JSON payloads against a small JSON Schema subset (stdlib only)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


class SchemaError(Exception):
    def __init__(self, path: str, message: str) -> None:
        super().__init__(f"{path}: {message}")
        self.path = path
        self.message = message


def load_json(path: Path) -> Any:
    if not path.is_file():
        raise FileNotFoundError(f"file not found: {path}")
    text = path.read_text(encoding="utf-8-sig")
    try:
        return json.loads(text)
    except json.JSONDecodeError as ex:
        raise ValueError(f"invalid JSON in {path}: {ex}") from ex


def _type_name(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int) and not isinstance(value, bool):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _json_equal(left: Any, right: Any) -> bool:
    """Compare values with JSON-type awareness (True != 1)."""
    if type(left) is not type(right):
        # Allow int/float numeric equality without bool mixing.
        if isinstance(left, bool) or isinstance(right, bool):
            return False
        if isinstance(left, (int, float)) and isinstance(right, (int, float)):
            return float(left) == float(right)
        return False
    return left == right


def validate(instance: Any, schema: Any, path: str = "$") -> None:
    if not isinstance(schema, dict):
        raise SchemaError(path, "schema must be an object")

    expected = schema.get("type")
    if expected is not None:
        actual = _type_name(instance)
        allowed = expected if isinstance(expected, list) else [expected]
        ok = actual in allowed or (actual == "integer" and "number" in allowed)
        if not ok:
            raise SchemaError(path, f"expected type {allowed}, got {actual}")

    if "const" in schema:
        if not _json_equal(instance, schema["const"]):
            raise SchemaError(path, f"value {instance!r} is not const {schema['const']!r}")

    if "enum" in schema:
        options = schema["enum"]
        if not isinstance(options, list):
            raise SchemaError(path, "enum must be an array")
        if not any(_json_equal(instance, option) for option in options):
            raise SchemaError(path, f"value {instance!r} not in enum {options}")

    if "minLength" in schema or "maxLength" in schema or "pattern" in schema:
        if isinstance(instance, str):
            length = len(instance)
            if "minLength" in schema and length < schema["minLength"]:
                raise SchemaError(path, f"string shorter than minLength {schema['minLength']}")
            if "maxLength" in schema and length > schema["maxLength"]:
                raise SchemaError(path, f"string longer than maxLength {schema['maxLength']}")
            if "pattern" in schema:
                pattern = schema["pattern"]
                if not isinstance(pattern, str):
                    raise SchemaError(path, "pattern must be a string")
                try:
                    matched = re.search(pattern, instance) is not None
                except re.error as ex:
                    raise SchemaError(path, f"invalid pattern: {ex}") from ex
                if not matched:
                    raise SchemaError(path, f"string does not match pattern {pattern!r}")

    if (
        "minimum" in schema
        or "maximum" in schema
        or "exclusiveMinimum" in schema
        or "exclusiveMaximum" in schema
    ):
        if isinstance(instance, (int, float)) and not isinstance(instance, bool):
            number = float(instance)
            if "minimum" in schema and number < float(schema["minimum"]):
                raise SchemaError(path, f"number below minimum {schema['minimum']}")
            if "maximum" in schema and number > float(schema["maximum"]):
                raise SchemaError(path, f"number above maximum {schema['maximum']}")
            if "exclusiveMinimum" in schema and number <= float(schema["exclusiveMinimum"]):
                raise SchemaError(
                    path, f"number not above exclusiveMinimum {schema['exclusiveMinimum']}"
                )
            if "exclusiveMaximum" in schema and number >= float(schema["exclusiveMaximum"]):
                raise SchemaError(
                    path, f"number not below exclusiveMaximum {schema['exclusiveMaximum']}"
                )

    wants_object = (
        schema.get("type") == "object"
        or "properties" in schema
        or "required" in schema
        or "minProperties" in schema
        or "maxProperties" in schema
        or "additionalProperties" in schema
    )
    if wants_object:
        if not isinstance(instance, dict):
            raise SchemaError(path, "expected object")
        required = schema.get("required", [])
        if not isinstance(required, list):
            raise SchemaError(path, "required must be an array")
        for key in required:
            if key not in instance:
                raise SchemaError(path, f"missing required property '{key}'")
        props = schema.get("properties", {})
        if not isinstance(props, dict):
            raise SchemaError(path, "properties must be an object")
        for key, subschema in props.items():
            if key in instance:
                validate(instance[key], subschema, f"{path}.{key}")

        count = len(instance)
        if "minProperties" in schema:
            try:
                minimum = int(schema["minProperties"])
            except (TypeError, ValueError) as ex:
                raise SchemaError(path, "minProperties must be an integer") from ex
            if count < minimum:
                raise SchemaError(path, f"object has fewer than minProperties {minimum}")
        if "maxProperties" in schema:
            try:
                maximum = int(schema["maxProperties"])
            except (TypeError, ValueError) as ex:
                raise SchemaError(path, "maxProperties must be an integer") from ex
            if count > maximum:
                raise SchemaError(path, f"object has more than maxProperties {maximum}")

        if "additionalProperties" in schema:
            additional = schema["additionalProperties"]
            extras = [key for key in instance if key not in props]
            if additional is False and extras:
                raise SchemaError(path, f"unexpected property '{extras[0]}'")
            if isinstance(additional, dict):
                for key in extras:
                    validate(instance[key], additional, f"{path}.{key}")
            elif additional not in (True, False) and not isinstance(additional, dict):
                raise SchemaError(path, "additionalProperties must be a boolean or schema object")

    wants_array = (
        schema.get("type") == "array"
        or "items" in schema
        or "minItems" in schema
        or "maxItems" in schema
        or "uniqueItems" in schema
    )
    if wants_array:
        if not isinstance(instance, list):
            raise SchemaError(path, "expected array")
        count = len(instance)
        if "minItems" in schema:
            try:
                minimum = int(schema["minItems"])
            except (TypeError, ValueError) as ex:
                raise SchemaError(path, "minItems must be an integer") from ex
            if count < minimum:
                raise SchemaError(path, f"array shorter than minItems {minimum}")
        if "maxItems" in schema:
            try:
                maximum = int(schema["maxItems"])
            except (TypeError, ValueError) as ex:
                raise SchemaError(path, "maxItems must be an integer") from ex
            if count > maximum:
                raise SchemaError(path, f"array longer than maxItems {maximum}")
        if schema.get("uniqueItems") is True:
            for i, left in enumerate(instance):
                for right in instance[i + 1 :]:
                    if _json_equal(left, right):
                        raise SchemaError(path, "array items are not unique")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for i, item in enumerate(instance):
                validate(item, item_schema, f"{path}[{i}]")



def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate JSON with a schema subset")
    parser.add_argument("--schema", required=True, help="Path to schema JSON")
    parser.add_argument("--data", required=True, help="Path to data JSON")
    args = parser.parse_args(argv)

    try:
        schema = load_json(Path(args.schema))
        data = load_json(Path(args.data))
    except (FileNotFoundError, ValueError) as ex:
        print(f"error: {ex}", file=sys.stderr)
        return 2

    try:
        validate(data, schema)
    except SchemaError as ex:
        print(f"INVALID: {ex}", file=sys.stderr)
        return 1
    print("VALID")
    return 0


def run() -> None:
    raise SystemExit(main())


if __name__ == "__main__":
    run()
