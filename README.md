# envcheck

CLI tool for validating, diffing, and generating `.env` files against a schema, built on the Python standard library.

## Install

```bash
pip install .
```

Requires Python 3.11+.

## Commands

### `check`

Validate `.env` against either `.env.schema` or a `.toml` schema:

```bash
envcheck check .env -s .env.schema
envcheck check .env -s env.schema.toml --strict
envcheck check .env -s .env.schema --json
```

Exit codes: `0` valid, `1` validation error, `2` missing or invalid input file.

### `diff`

Compare two `.env` files with sensitive keys automatically masked:

```bash
envcheck diff .env.local .env.prod
envcheck diff .env.local .env.prod --fail-on-diff
envcheck diff .env.local .env.prod --reveal
```

### `generate-example`

Emit a documented `.env.example` directly from the schema:

```bash
envcheck generate-example -s .env.schema -o .env.example
```

## Schema Formats

Flat `.env.schema`:

```ini
# Runtime mode
APP_ENV=enum|choices:dev,staging,prod
PORT=int|default:8000
DEBUG=bool|default:false
DATABASE_URL=url
ADMIN_EMAIL=email
SECRET_KEY=secret|min_length:24
```

TOML (`*.toml`):

```toml
[APP_ENV]
type = "enum"
choices = ["dev", "staging", "prod"]
default = "dev"

[DATABASE_URL]
type = "url"
description = "Postgres connection string"

[SECRET_KEY]
type = "secret"
min_length = 24
```

Supported types: `str`, `int`, `float`, `bool`, `url`, `email`, `enum`, `secret`.
Constraints: `optional`, `required`, `default`, `min_length`, `max_length`, `pattern`, `choices`.

## License

MIT
