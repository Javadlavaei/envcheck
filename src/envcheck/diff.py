from __future__ import annotations

import re
from dataclasses import dataclass

from envcheck.schema import FieldRule

SECRET_KEY_RE = re.compile(r"(secret|token|password|passwd|api_?key|private_?key)", re.IGNORECASE)


def mask_value(key: str, value: str, *, is_secret: bool = False) -> str:
    if not value:
        return ""
    if is_secret or SECRET_KEY_RE.search(key):
        if len(value) <= 4:
            return "****"
        return f"{value[:2]}***{value[-2:]}"
    return value


@dataclass(frozen=True)
class DiffRow:
    key: str
    status: str
    left: str | None
    right: str | None


def diff_envs(
    left: dict[str, str],
    right: dict[str, str],
    *,
    reveal: bool = False,
) -> list[DiffRow]:
    rows: list[DiffRow] = []
    for key in sorted(set(left) | set(right)):
        in_left = key in left
        in_right = key in right
        if in_left and not in_right:
            val = left[key] if reveal else mask_value(key, left[key])
            rows.append(DiffRow(key=key, status="removed", left=val, right=None))
        elif in_right and not in_left:
            val = right[key] if reveal else mask_value(key, right[key])
            rows.append(DiffRow(key=key, status="added", left=None, right=val))
        elif left[key] != right[key]:
            lv = left[key] if reveal else mask_value(key, left[key])
            rv = right[key] if reveal else mask_value(key, right[key])
            rows.append(DiffRow(key=key, status="changed", left=lv, right=rv))
    return rows


def render_example(schema: dict[str, FieldRule]) -> str:
    lines: list[str] = []
    for key, rule in schema.items():
        if rule.description:
            lines.append(f"# {rule.description}")
        if rule.default is not None:
            lines.append(f"{key}={rule.default}")
        elif rule.type == "enum" and rule.choices:
            lines.append(f"{key}={rule.choices[0]}")
        elif rule.type == "bool":
            lines.append(f"{key}=false")
        elif rule.type == "int":
            lines.append(f"{key}=0")
        elif rule.type == "url":
            lines.append(f"{key}=https://example.com")
        elif rule.type == "email":
            lines.append(f"{key}=user@example.com")
        elif rule.type == "secret":
            lines.append(f"{key}=change-me-to-a-strong-secret")
        else:
            lines.append(f"{key}=")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
