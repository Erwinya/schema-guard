# schema-guard

Validate JSON documents against a **small JSON Schema subset** with no third-party dependencies.

Supported keywords: `type`, `required`, `properties`, `items`, `enum`, `minLength`, `maxLength`, `minimum`, `maximum`.

## Status

Validation CLI, packaging, unit tests, and CI (Python 3.10 / 3.12).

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
