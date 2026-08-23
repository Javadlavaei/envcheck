from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

from envcheck.parser import ParseResult
from envcheck.schema import FieldRule

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
BOOL_VALUES = frozenset({"true", "false", "1", "0", "yes", "no", "on", "off"})
PLACEHOLDER_SECRETS = frozenset(
    {
        "changeme",
        "change-me",
        "change_me",
        "secret",
        "password",
        "your-secret-key",
        "replace_me",
        "todo",
        "example",
        "test",
    }
)


@dataclass(frozen=True)
class Issue:
    level: str
    code: str
    key: str | None
    message: str
    line: int | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "level": self.level,
            "code": self.code,
            "key": self.key,
            "message": self.message,
            "line": self.line,
        }


@dataclass
class ValidationReport:
    issues: list[Issue]

    @property
    def ok(self) -> bool:
        return not any(i.level == "error" for i in self.issues)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.level == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.level == "warning")


def _check_type(rule: FieldRule, value: str) -> str | None:
    if rule.type == "int":
        try:
            int(value)
        except ValueError:
            return f"expected int, got {value!r}"
    elif rule.type == "float":
        try:
            float(value)
        except ValueError:
            return f"expected float, got {value!r}"
    elif rule.type == "bool":
        if value.lower() not in BOOL_VALUES:
            return f"expected bool (true/false/1/0/yes/no), got {value!r}"
    elif rule.type == "url":
        parsed = urlparse(value)
        if not parsed.scheme or not parsed.netloc:
            return f"expected valid URL with scheme and host, got {value!r}"
    elif rule.type == "email":
        if not EMAIL_RE.match(value):
            return f"expected valid email address, got {value!r}"
    elif rule.type == "enum":
        if value not in rule.choices:
            allowed = ", ".join(rule.choices)
            return f"value {value!r} not in allowed choices: {allowed}"
    elif rule.type == "secret":
        min_len = rule.min_length if rule.min_length is not None else 12
        if len(value) < min_len:
            return f"secret is shorter than minimum length {min_len}"
        if value.strip().lower() in PLACEHOLDER_SECRETS:
            return "secret appears to be a placeholder value"
    return None


def validate_env(
    parsed: ParseResult,
    schema: dict[str, FieldRule],
    *,
    strict: bool = False,
) -> ValidationReport:
    issues: list[Issue] = []

    for lineno, err in parsed.errors:
        issues.append(Issue(level="error", code="syntax", key=None, message=err, line=lineno))

    for key, first_line, dup_line in parsed.duplicates:
        issues.append(
            Issue(
                level="error" if strict else "warning",
                code="duplicate",
                key=key,
                message=f"duplicate key (first defined on line {first_line})",
                line=dup_line,
            )
        )

    line_by_key = {e.key: e.line for e in parsed.entries}

    for key, rule in schema.items():
        if key not in parsed.values or parsed.values[key] == "":
            if rule.required and rule.default is None:
                issues.append(
                    Issue(
                        level="error",
                        code="missing",
                        key=key,
                        message="required variable is missing or empty",
                    )
                )
            continue

        value = parsed.values[key]
        type_err = _check_type(rule, value)
        if type_err:
            issues.append(
                Issue(
                    level="error",
                    code="type",
                    key=key,
                    message=type_err,
                    line=line_by_key.get(key),
                )
            )
            continue

        if rule.type != "secret" and rule.min_length is not None and len(value) < rule.min_length:
            issues.append(
                Issue(
                    level="error",
                    code="min_length",
                    key=key,
                    message=f"length {len(value)} is less than {rule.min_length}",
                    line=line_by_key.get(key),
                )
            )

        if rule.max_length is not None and len(value) > rule.max_length:
            issues.append(
                Issue(
                    level="error",
                    code="max_length",
                    key=key,
                    message=f"length {len(value)} exceeds {rule.max_length}",
                    line=line_by_key.get(key),
                )
            )

        if rule.pattern and not re.search(rule.pattern, value):
            issues.append(
                Issue(
                    level="error",
                    code="pattern",
                    key=key,
                    message=f"value does not match pattern {rule.pattern!r}",
                    line=line_by_key.get(key),
                )
            )

    if strict:
        for key in sorted(set(parsed.values) - set(schema)):
            issues.append(
                Issue(
                    level="error",
                    code="unknown",
                    key=key,
                    message="variable is not declared in schema",
                    line=line_by_key.get(key),
                )
            )

    return ValidationReport(issues=issues)
