from __future__ import annotations

import argparse
from pathlib import Path
import sys

from envcheck import __version__
from envcheck.parser import parse_file
from envcheck.schema import SchemaError, load_schema
from envcheck.validator import ValidationReport, validate_env


def _print_text_report(report: ValidationReport) -> None:
    if not report.issues:
        print("OK: no issues found.")
        return
    for issue in report.issues:
        loc = f" (line {issue.line})" if issue.line else ""
        key = f" {issue.key}" if issue.key else ""
        print(f"{issue.level.upper():7s} [{issue.code}]{key}{loc}: {issue.message}")
    print(f"\nSummary: {report.error_count} error(s), {report.warning_count} warning(s)")


def _cmd_check(args: argparse.Namespace) -> int:
    env_path = Path(args.env)
    schema_path = Path(args.schema)
    if not env_path.is_file():
        print(f"error: env file not found: {env_path}", file=sys.stderr)
        return 2
    if not schema_path.is_file():
        print(f"error: schema file not found: {schema_path}", file=sys.stderr)
        return 2
    try:
        schema = load_schema(schema_path)
    except SchemaError as exc:
        print(f"error: invalid schema: {exc}", file=sys.stderr)
        return 2

    parsed = parse_file(env_path)
    report = validate_env(parsed, schema, strict=args.strict)
    _print_text_report(report)
    return 0 if report.ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envcheck",
        description="Validate .env files against a schema.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="validate a .env file against a schema")
    check.add_argument("env", nargs="?", default=".env")
    check.add_argument("-s", "--schema", default=".env.schema")
    check.add_argument("--strict", action="store_true", help="fail on unknown keys and duplicates")
    check.set_defaults(func=_cmd_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
