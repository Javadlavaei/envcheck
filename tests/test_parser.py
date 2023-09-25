from envcheck.parser import parse_text


def test_basic_pairs_and_comments():
    raw = """
    # database settings
    DB_HOST=localhost
    DB_PORT=5432 # default postgres port
    export DEBUG=true
    """
    res = parse_text(raw)
    assert res.errors == []
    assert res.values == {
        "DB_HOST": "localhost",
        "DB_PORT": "5432",
        "DEBUG": "true",
    }


def test_quoted_and_escaped_values():
    raw = 'API_KEY="abc#123"\nGREETING="hello\\nworld"\nRAW=\'a\\nb#c\'\n'
    res = parse_text(raw)
    assert res.errors == []
    assert res.values["API_KEY"] == "abc#123"
    assert res.values["GREETING"] == "hello\nworld"
    assert res.values["RAW"] == "a\\nb#c"


def test_multiline_double_quoted():
    raw = 'PRIVATE_KEY="line1\nline2\nline3"\nAFTER=ok\n'
    res = parse_text(raw)
    assert res.errors == []
    assert res.values["PRIVATE_KEY"] == "line1\nline2\nline3"
    assert res.values["AFTER"] == "ok"


def test_duplicates_and_invalid_lines():
    raw = """
    FOO=1
    BAR
    FOO=2
    1BAD=val
    """
    res = parse_text(raw)
    assert res.duplicates == [("FOO", 2, 4)]
    assert len(res.errors) == 2
    assert res.values["FOO"] == "2"


def test_unterminated_quote_reports_error():
    res = parse_text('KEY="oops\n')
    assert len(res.errors) == 1
