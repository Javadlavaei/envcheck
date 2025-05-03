import pytest

from envcheck.schema import SchemaError, load_schema, parse_schema_text, parse_toml_schema


def test_parses_field_descriptions_and_defaults():
    rules = parse_schema_text(
        """
        # HTTP listen port
        PORT=int|default:8000
        APP_ENV=enum|choices:dev,prod
        """
    )
    assert rules["PORT"].description == "HTTP listen port"
    assert rules["PORT"].default == "8000"
    assert rules["PORT"].required is False
    assert rules["APP_ENV"].choices == ("dev", "prod")


def test_parses_toml_schema(tmp_path):
    toml_text = """
    [DATABASE_URL]
    type = "url"
    description = "Postgres DSN"

    [APP_ENV]
    type = "enum"
    choices = ["dev", "staging", "prod"]
    default = "dev"
    """
    rules = parse_toml_schema(toml_text)
    assert rules["DATABASE_URL"].type == "url"
    assert rules["DATABASE_URL"].description == "Postgres DSN"
    assert rules["APP_ENV"].required is False
    assert rules["APP_ENV"].choices == ("dev", "staging", "prod")

    schema_file = tmp_path / "env.schema.toml"
    schema_file.write_text(toml_text, encoding="utf-8")
    assert load_schema(schema_file).keys() == {"DATABASE_URL", "APP_ENV"}


def test_invalid_schema_raises():
    with pytest.raises(SchemaError):
        parse_schema_text("MODE=enum\n")
    with pytest.raises(SchemaError):
        parse_schema_text("FOO=bogus\n")
    with pytest.raises(SchemaError):
        parse_schema_text("not_an_assignment\n")
    with pytest.raises(SchemaError):
        parse_toml_schema("PORT = 8000\n")
