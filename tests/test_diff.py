from envcheck.diff import diff_envs, mask_value, render_example
from envcheck.schema import parse_schema_text


def test_masks_sensitive_keys():
    assert mask_value("API_TOKEN", "abcdef123456") == "ab***56"
    assert mask_value("DB_PASSWORD", "1234") == "****"
    assert mask_value("PORT", "8000") == "8000"


def test_diff_detects_add_remove_change():
    left = {"A": "1", "B": "2", "SECRET_KEY": "oldsecretvalue"}
    right = {"A": "1", "C": "3", "SECRET_KEY": "newsecretvalue"}
    rows = {r.key: r for r in diff_envs(left, right)}
    assert "A" not in rows
    assert rows["B"].status == "removed"
    assert rows["C"].status == "added"
    assert rows["SECRET_KEY"].status == "changed"
    assert "***" in rows["SECRET_KEY"].left
    assert "***" in rows["SECRET_KEY"].right


def test_render_example():
    schema = parse_schema_text(
        """
        # Service port
        PORT=int|default:8080
        SECRET_KEY=secret
        MODE=enum|choices:dev,prod
        """
    )
    out = render_example(schema)
    assert "# Service port" in out
    assert "PORT=8080" in out
    assert "MODE=dev" in out
    assert "SECRET_KEY=change-me" in out
