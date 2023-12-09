# envcheck

Zero-dependency Python CLI to validate `.env` files against a schema before your app crashes at runtime.

## Install

```bash
pip install .
```

Requires Python 3.11+.

## Quick Start

Create a `.env.schema`:

```ini
# Runtime mode
APP_ENV=enum|choices:dev,staging,prod
PORT=int|default:8000
DEBUG=bool|default:false
DATABASE_URL=url
ADMIN_EMAIL=email
SECRET_KEY=secret|min_length:24
```

Run validation:

```bash
envcheck check .env -s .env.schema
```

Pass `--strict` in CI to fail on unknown variables and duplicate keys:

```bash
envcheck check .env -s .env.schema --strict
```

Exit codes: `0` valid, `1` validation error, `2` missing or invalid input file.

## Schema Types

- `str`, `int`, `float`, `bool`
- `url` (requires scheme and host)
- `email`
- `enum` (with `choices:a,b,c`)
- `secret` (rejects short values and common placeholders like `changeme`)

Modifiers: `optional`, `required`, `default:<val>`, `min_length:<n>`, `max_length:<n>`, `pattern:<regex>`.

## License

MIT
