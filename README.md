# schema-guard

Validate JSON documents against a **small JSON Schema subset** with no third-party dependencies.

Supported keywords: `type`, `required`, `properties`, `items`, `enum`, `const`, `minLength`, `maxLength`, `pattern`, `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `minItems`, `maxItems`, `uniqueItems`, `minProperties`, `maxProperties`, `additionalProperties`.

## Status

Validation CLI, packaging, unit tests, and CI (Python 3.10 / 3.12 + Windows PowerShell smoke).

## Run

```powershell
python src\schema_guard.py --schema samples\ncr.schema.json --data samples\ncr.valid.json
python src\schema_guard.py --schema samples\ncr.schema.json --data samples\ncr.invalid.json
```

Install locally (optional):

```powershell
pip install -e .
schema-guard --schema samples\ncr.schema.json --data samples\ncr.valid.json
```

## Scalar constraints

```json
{
  "type": "object",
  "properties": {
    "title": { "type": "string", "minLength": 2, "maxLength": 80 },
    "qty": { "type": "number", "minimum": 0, "maximum": 1000 }
  }
}
```

`enum` compares with JSON-type awareness (`true` is not `1`).

## Collection constraints

```json
{
  "type": "object",
  "minProperties": 1,
  "maxProperties": 3,
  "additionalProperties": false,
  "properties": {
    "tags": { "type": "array", "minItems": 1, "maxItems": 5, "items": { "type": "string" } }
  }
}
```

`additionalProperties` may be `false`, `true`, or a nested schema for unknown keys.

## Pattern, const, and uniqueness

```json
{
  "type": "object",
  "properties": {
    "ncr_number": { "type": "string", "pattern": "^NCR-[0-9]+$" },
    "status": { "const": "OPEN" },
    "score": { "type": "number", "exclusiveMinimum": 0, "exclusiveMaximum": 100 },
    "tags": { "type": "array", "uniqueItems": true, "items": { "type": "string" } }
  }
}
```

`pattern` uses Python `re.search`. `uniqueItems` compares with the same JSON-type rules as `enum` / `const`.

## Development

```powershell
pip install -e ".[dev]"
pytest
```

## Requirements

- Python 3.10+
- Standard library only (pytest optional for tests)

## Exit codes

- `0` — VALID / success
- `1` — INVALID document
- `2` — missing file / bad JSON / usage error

In PowerShell:

```powershell
python src\schema_guard.py --schema samples\ncr.schema.json --data samples\ncr.valid.json
if ($LASTEXITCODE -ne 0) { Write-Host "schema-guard failed with exit $LASTEXITCODE" }
```

## License

MIT
