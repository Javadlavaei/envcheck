import pytest

from envcheck.schema import SchemaError, parse_schema_text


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


def test_invalid_schema_raises():
    with pytest.raises(SchemaError):
        parse_schema_text("MODE=enum\n")
    with pytest.raises(SchemaError):
        parse_schema_text("FOO=bogus\n")
    with pytest.raises(SchemaError):
        parse_schema_text("not_an_assignment\n")
