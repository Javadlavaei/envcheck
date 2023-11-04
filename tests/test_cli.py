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


def test_cli_check_fails_on_bad_env(tmp_path: Path, capsys):
    env = tmp_path / ".env"
    schema = tmp_path / ".env.schema"
    env.write_text("PORT=abc\n", encoding="utf-8")
    schema.write_text("PORT=int\nAPI_KEY=str\n", encoding="utf-8")
    code = main(["check", str(env), "-s", str(schema)])
    assert code == 1
    out = capsys.readouterr().out
    assert "PORT" in out
    assert "API_KEY" in out


def test_cli_missing_file_returns_2(tmp_path: Path):
    assert main(["check", str(tmp_path / "nope"), "-s", str(tmp_path / "missing")]) == 2
