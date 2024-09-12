import json
from pathlib import Path

from envcheck.cli import main


def test_cli_check_passes(tmp_path: Path, capsys):
    env = tmp_path / ".env"
    schema = tmp_path / ".env.schema"
    env.write_text("PORT=8080\nDEBUG=false\n", encoding="utf-8")
    schema.write_text("PORT=int\nDEBUG=bool\n", encoding="utf-8")
    code = main(["check", str(env), "-s", str(schema)])
    assert code == 0
    assert "OK:" in capsys.readouterr().out


def test_cli_check_json_output(tmp_path: Path, capsys):
    env = tmp_path / ".env"
    schema = tmp_path / ".env.schema"
    env.write_text("PORT=abc\n", encoding="utf-8")
    schema.write_text("PORT=int\nAPI_KEY=str\n", encoding="utf-8")
    code = main(["check", str(env), "-s", str(schema), "--json"])
    assert code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert payload["errors"] == 2


def test_cli_diff_and_generate_example(tmp_path: Path, capsys):
    a = tmp_path / "a.env"
    b = tmp_path / "b.env"
    a.write_text("PORT=8000\n", encoding="utf-8")
    b.write_text("PORT=9000\n", encoding="utf-8")
    assert main(["diff", str(a), str(b), "--fail-on-diff"]) == 1
    assert "~ PORT: 8000 -> 9000" in capsys.readouterr().out

    schema = tmp_path / ".env.schema"
    out_file = tmp_path / ".env.example"
    schema.write_text("PORT=int|default:8000\n", encoding="utf-8")
    assert main(["generate-example", "-s", str(schema), "-o", str(out_file)]) == 0
    assert "PORT=8000" in out_file.read_text(encoding="utf-8")


def test_cli_missing_file_returns_2(tmp_path: Path):
    assert main(["check", str(tmp_path / "nope"), "-s", str(tmp_path / "missing")]) == 2
