from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from envcheck import __version__
from envcheck.diff import diff_envs, render_example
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
    if args.json:
        payload = {
            "ok": report.ok,
            "errors": report.error_count,
            "warnings": report.warning_count,
            "issues": [i.to_dict() for i in report.issues],
        }
        print(json.dumps(payload, indent=2))
    else:
        _print_text_report(report)
    return 0 if report.ok else 1


def _cmd_diff(args: argparse.Namespace) -> int:
    left_path = Path(args.left)
    right_path = Path(args.right)
    for p in (left_path, right_path):
        if not p.is_file():
            print(f"error: file not found: {p}", file=sys.stderr)
            return 2
    rows = diff_envs(parse_file(left_path).values, parse_file(right_path).values, reveal=args.reveal)
    if not rows:
        print("No differences.")
        return 0
    for row in rows:
        if row.status == "added":
            print(f"+ {row.key}={row.right}")
        elif row.status == "removed":
            print(f"- {row.key}={row.left}")
        else:
            print(f"~ {row.key}: {row.left} -> {row.right}")
    return 1 if args.fail_on_diff else 0


def _cmd_generate_example(args: argparse.Namespace) -> int:
    schema_path = Path(args.schema)
    if not schema_path.is_file():
        print(f"error: schema file not found: {schema_path}", file=sys.stderr)
        return 2
    try:
        schema = load_schema(schema_path)
    except SchemaError as exc:
        print(f"error: invalid schema: {exc}", file=sys.stderr)
        return 2
    content = render_example(schema)
    if args.output == "-":
        sys.stdout.write(content)
    else:
        Path(args.output).write_text(content, encoding="utf-8")
        print(f"Wrote {args.output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envcheck",
        description="Validate, diff, and generate .env files from a schema.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="validate a .env file against a schema")
    check.add_argument("env", nargs="?", default=".env")
    check.add_argument("-s", "--schema", default=".env.schema")
    check.add_argument("--strict", action="store_true", help="fail on unknown keys and duplicates")
    check.add_argument("--json", action="store_true", help="emit JSON report for CI")
    check.set_defaults(func=_cmd_check)

    diff = sub.add_parser("diff", help="compare two .env files with secret redaction")
    diff.add_argument("left")
    diff.add_argument("right")
    diff.add_argument("--reveal", action="store_true", help="show unmasked secret values")
    diff.add_argument("--fail-on-diff", action="store_true", help="exit 1 if files differ")
    diff.set_defaults(func=_cmd_diff)

    gen = sub.add_parser("generate-example", help="generate .env.example from a schema")
    gen.add_argument("-s", "--schema", default=".env.schema")
    gen.add_argument("-o", "--output", default=".env.example")
    gen.set_defaults(func=_cmd_generate_example)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
