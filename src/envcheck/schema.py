from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

VALID_TYPES = frozenset({"str", "int", "float", "bool", "url", "email", "enum", "secret"})


@dataclass(frozen=True)
class FieldRule:
    key: str
    type: str = "str"
    required: bool = True
    default: str | None = None
    min_length: int | None = None
    max_length: int | None = None
    pattern: str | None = None
    choices: tuple[str, ...] = field(default_factory=tuple)
    description: str = ""


class SchemaError(ValueError):
    pass


def _parse_bool(raw: str) -> bool:
    low = raw.strip().lower()
    if low in {"1", "true", "yes", "on"}:
        return True
    if low in {"0", "false", "no", "off"}:
        return False
    raise SchemaError(f"invalid boolean value in schema: {raw!r}")


def parse_schema_text(text: str) -> dict[str, FieldRule]:
    rules: dict[str, FieldRule] = {}
    pending_comment = ""
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            pending_comment = ""
            continue
        if line.startswith("#"):
            pending_comment = line.lstrip("#").strip()
            continue
        if "=" not in line:
            raise SchemaError(f"line {lineno}: expected KEY=spec")
        key, spec = (part.strip() for part in line.split("=", 1))
        if not key:
            raise SchemaError(f"line {lineno}: empty key")
        field_type = "str"
        required = True
        default: str | None = None
        min_length: int | None = None
        max_length: int | None = None
        pattern: str | None = None
        choices: tuple[str, ...] = ()

        if spec:
            parts = [p.strip() for p in spec.split("|") if p.strip()]
            for part in parts:
                if ":" in part:
                    opt, val = (s.strip() for s in part.split(":", 1))
                    if opt == "type":
                        field_type = val
                    elif opt == "required":
                        required = _parse_bool(val)
                    elif opt == "default":
                        default = val
                        required = False
                    elif opt == "min_length":
                        min_length = int(val)
                    elif opt == "max_length":
                        max_length = int(val)
                    elif opt == "pattern":
                        pattern = val
                    elif opt == "choices":
                        choices = tuple(c.strip() for c in val.split(",") if c.strip())
                    else:
                        raise SchemaError(f"line {lineno}: unknown option {opt!r}")
                elif part == "optional":
                    required = False
                elif part == "required":
                    required = True
                elif part in VALID_TYPES:
                    field_type = part
                else:
                    raise SchemaError(f"line {lineno}: unknown token {part!r}")

        if field_type not in VALID_TYPES:
            raise SchemaError(f"line {lineno}: unsupported type {field_type!r}")
        if field_type == "enum" and not choices:
            raise SchemaError(f"line {lineno}: enum {key!r} requires choices")

        rules[key] = FieldRule(
            key=key,
            type=field_type,
            required=required,
            default=default,
            min_length=min_length,
            max_length=max_length,
            pattern=pattern,
            choices=choices,
            description=pending_comment,
        )
        pending_comment = ""
    return rules


def parse_toml_schema(text: str) -> dict[str, FieldRule]:
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise SchemaError(f"invalid TOML schema: {exc}") from exc

    rules: dict[str, FieldRule] = {}
    for key, spec in raw.items():
        if not isinstance(spec, dict):
            raise SchemaError(f"{key}: expected a table of options")
        field_type = str(spec.get("type", "str"))
        if field_type not in VALID_TYPES:
            raise SchemaError(f"{key}: unsupported type {field_type!r}")
        choices = tuple(str(c) for c in spec.get("choices", ()))
        if field_type == "enum" and not choices:
            raise SchemaError(f"{key}: enum requires choices")
        default = str(spec["default"]) if "default" in spec else None
        required = bool(spec.get("required", default is None))
        rules[key] = FieldRule(
            key=key,
            type=field_type,
            required=required,
            default=default,
            min_length=spec.get("min_length"),
            max_length=spec.get("max_length"),
            pattern=spec.get("pattern"),
            choices=choices,
            description=str(spec.get("description", "")),
        )
    return rules


def load_schema(path: str | Path) -> dict[str, FieldRule]:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".toml":
        return parse_toml_schema(text)
    return parse_schema_text(text)
