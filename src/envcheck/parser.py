from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EnvEntry:
    key: str
    value: str
    line: int


@dataclass
class ParseResult:
    values: dict[str, str]
    entries: list[EnvEntry]
    duplicates: list[tuple[str, int, int]]
    errors: list[tuple[int, str]]


def parse_text(text: str) -> ParseResult:
    values: dict[str, str] = {}
    entries: list[EnvEntry] = []
    seen_lines: dict[str, int] = {}
    duplicates: list[tuple[str, int, int]] = []
    errors: list[tuple[int, str]] = []

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            errors.append((lineno, f"missing '=' in line: {line}"))
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key:
            errors.append((lineno, "empty variable name"))
            continue
        if key in seen_lines:
            duplicates.append((key, seen_lines[key], lineno))
        else:
            seen_lines[key] = lineno
        values[key] = val
        entries.append(EnvEntry(key=key, value=val, line=lineno))

    return ParseResult(values=values, entries=entries, duplicates=duplicates, errors=errors)


def parse_file(path: str | Path) -> ParseResult:
    return parse_text(Path(path).read_text(encoding="utf-8"))
