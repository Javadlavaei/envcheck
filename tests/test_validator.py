from envcheck.parser import parse_text
from envcheck.schema import parse_schema_text
from envcheck.validator import validate_env


def test_valid_env_passes():
    schema = parse_schema_text(
        """
        APP_ENV=enum|choices:dev,staging,prod
        PORT=int
        DEBUG=bool|default:false
        DATABASE_URL=url
        ADMIN_EMAIL=email
        SECRET_KEY=secret|min_length:16
        """
    )
    parsed = parse_text(
        """
        APP_ENV=prod
        PORT=8000
        DATABASE_URL=https://db.example.com/app
        ADMIN_EMAIL=ops@example.com
        SECRET_KEY=9x8c7v6b5n4m3k2j1h
        """
    )
    report = validate_env(parsed, schema)
    assert report.ok
    assert report.error_count == 0


def test_reports_missing_and_bad_types():
    schema = parse_schema_text(
        """
        PORT=int
        DEBUG=bool
        APP_URL=url
        EMAIL=email
        MISSING_KEY=str
        """
    )
    parsed = parse_text(
        """
        PORT=not-a-number
        DEBUG=maybe
        APP_URL=localhost
        EMAIL=not-an-email
        """
    )
    report = validate_env(parsed, schema)
    assert not report.ok
    codes = {(i.code, i.key) for i in report.issues}
    assert ("type", "PORT") in codes
    assert ("type", "DEBUG") in codes
    assert ("type", "APP_URL") in codes
    assert ("type", "EMAIL") in codes
    assert ("missing", "MISSING_KEY") in codes


def test_placeholder_secret_rejected():
    schema = parse_schema_text("SECRET_KEY=secret|min_length:6\n")
    parsed = parse_text("SECRET_KEY=changeme\n")
    report = validate_env(parsed, schema)
    assert not report.ok
    assert report.issues[0].code == "type"


def test_strict_flags_unknown_keys():
    schema = parse_schema_text("PORT=int\n")
    parsed = parse_text("PORT=8000\nEXTRA=hello\n")
    assert validate_env(parsed, schema, strict=False).ok
    strict_report = validate_env(parsed, schema, strict=True)
    assert not strict_report.ok
    assert any(i.code == "unknown" and i.key == "EXTRA" for i in strict_report.issues)


def test_pattern_and_length_bounds():
    schema = parse_schema_text("CODE=str|min_length:4|max_length:8|pattern:^[A-Z0-9]+$\n")
    assert validate_env(parse_text("CODE=AB12\n"), schema).ok
    assert not validate_env(parse_text("CODE=ab12\n"), schema).ok
    assert not validate_env(parse_text("CODE=AB\n"), schema).ok
    assert not validate_env(parse_text("CODE=ABCDEFGHI\n"), schema).ok
