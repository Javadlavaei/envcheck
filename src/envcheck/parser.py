from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")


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


def _unescape_double(value: str) -> str:
    escapes = {"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}
    out: list[str] = []
    i = 0
    while i < len(value):
        ch = value[i]
        if ch == "\\" and i + 1 < len(value) and value[i + 1] in escapes:
            out.append(escapes[value[i + 1]])
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _strip_inline_comment(value: str) -> str:
    for idx, ch in enumerate(value):
        if ch == "#" and idx > 0 and value[idx - 1].isspace():
            return value[:idx].rstrip()
        if ch == "#" and idx == 0:
            return ""
    return value.rstrip()


def _parse_quoted(quote: str, rest: str, lines: list[str], idx: int) -> tuple[str, int, bool]:
    buf: list[str] = []
    cur = rest
    while True:
        i = 0
        while i < len(cur):
            ch = cur[i]
            if quote == '"' and ch == "\\" and i + 1 < len(cur):
                buf.append(ch)
                buf.append(cur[i + 1])
                i += 2
                continue
            if ch == quote:
                trailing = cur[i + 1 :].lstrip()
                if trailing and not trailing.startswith("#"):
                    return "".join(buf), idx, False
                raw_val = "".join(buf)
                return (_unescape_double(raw_val) if quote == '"' else raw_val), idx, True
            buf.append(ch)
            i += 1
        idx += 1
        if idx >= len(lines):
            return "".join(buf), idx - 1, False
        buf.append("\n")
        cur = lines[idx]


def parse_text(text: str) -> ParseResult:
    values: dict[str, str] = {}
    entries: list[EnvEntry] = []
    seen_lines: dict[str, int] = {}
    duplicates: list[tuple[str, int, int]] = []
    errors: list[tuple[int, str]] = []

    lines = text.splitlines()
    idx = 0
    while idx < len(lines):
        lineno = idx + 1
        line = lines[idx].strip()
        if not line or line.startswith("#"):
            idx += 1
            continue
        if line.startswith("export ") and "=" in line:
            line = line[len("export ") :].lstrip()
        if "=" not in line:
            errors.append((lineno, f"missing '=' in line: {line}"))
            idx += 1
            continue
        key, raw_val = line.split("=", 1)
        key = key.strip()
        raw_val = raw_val.lstrip()
        if not KEY_RE.match(key):
            errors.append((lineno, f"invalid key name: {key!r}"))
            idx += 1
            continue
        if raw_val and raw_val[0] in ("'", '"'):
            quote = raw_val[0]
            val, idx, ok = _parse_quoted(quote, raw_val[1:], lines, idx)
            if not ok:
                errors.append((lineno, f"unterminated or malformed quoted value for {key}"))
        else:
            val = _strip_inline_comment(raw_val)
        if key in seen_lines:
            duplicates.append((key, seen_lines[key], lineno))
        else:
            seen_lines[key] = lineno
        values[key] = val
        entries.append(EnvEntry(key=key, value=val, line=lineno))
        idx += 1

    return ParseResult(values=values, entries=entries, duplicates=duplicates, errors=errors)


def parse_file(path: str | Path) -> ParseResult:
    return parse_text(Path(path).read_text(encoding="utf-8"))
