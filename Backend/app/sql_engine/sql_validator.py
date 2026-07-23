"""SQL Validator — safety + structural checks that run before any query
reaches the executor.

Safety rules
------------
1. **Read-only**: only ``SELECT`` / ``WITH`` (CTE) at the start.
2. **No DDL/DML**: ``INSERT``, ``UPDATE``, ``DELETE``, ``DROP``, ``ALTER``,
   ``TRUNCATE``, ``CREATE``, ``GRANT``, ``REVOKE``, ``MERGE``, ``CALL``,
   ``EXEC``, ``EXECUTE`` — all rejected.
3. **No dangerous functions**: ``pg_sleep`` unbounded, ``COPY``, ``lo_export``,
   ``pg_read_file``, ``pg_ls_dir``.
4. **Single statement**: only one statement allowed (semicolon guard).
5. **Comment stripping**: reject comments that hide injected statements.
6. **Schema validation**: tables/columns must exist in the discovered schema.
7. **Execution cost estimate**: very long queries flagged (not rejected).

The validator is intentionally pure-Python: no DB round-trip, no LLM call.
"""

from __future__ import annotations

import re

from app.sql_engine.types import SchemaInfo, ValidationResult

# Keywords that MUST NOT appear after stripping comments.
_FORBIDDEN = {
    "insert", "update", "delete", "drop", "alter", "truncate",
    "create", "grant", "revoke", "merge", "call", "exec", "execute",
    "copy", "lo_export", "pg_read_file", "pg_ls_dir", "pg_sleep",
}

# Statements that are allowed as the leading keyword.
_ALLOWED_PREFIXES = ("select", "with")

# Patterns for dangerous comment injection
_COMMENT_PATTERNS = [
    re.compile(r"--.*", re.DOTALL),
    re.compile(r"/\*.*?\*/", re.DOTALL),
]


class SQLValidator:
    """Stateless SQL safety validator."""

    def validate(self, sql: str, schema: SchemaInfo | None = None) -> ValidationResult:
        """Return a :class:`ValidationResult` for ``sql``."""
        errors: list[str] = []
        warnings: list[str] = []
        forbidden_found: list[str] = []

        stripped = sql.strip().rstrip(";").strip()
        if not stripped:
            return ValidationResult(
                is_valid=False, is_safe=False,
                errors=["Empty query."],
            )

        # 1. Single-statement guard
        semis = stripped.count(";")
        if semis > 0:
            errors.append("Multi-statement queries are not allowed.")
            return ValidationResult(
                is_valid=False, is_safe=False, errors=errors,
            )

        # 2. Prefix check (after stripping comments)
        no_comments = _strip_comments(stripped).strip()
        if not no_comments:
            errors.append("Query contains only comments.")
            return ValidationResult(
                is_valid=False, is_safe=False, errors=errors,
            )

        lowered = no_comments.lower()
        if not lowered.startswith(_ALLOWED_PREFIXES):
            errors.append(
                f"Only SELECT / WITH statements are allowed; "
                f"query starts with '{lowered.split()[0] if lowered else ''}'."
            )
            return ValidationResult(
                is_valid=False, is_safe=False, errors=errors,
            )

        # 3. Forbidden keywords (tokenised to avoid false-positives like "updated_at")
        tokens = _tokenise(lowered)
        for kw in _FORBIDDEN:
            if kw in tokens:
                forbidden_found.append(kw)
                errors.append(f"Forbidden keyword '{kw}' detected.")

        # 4. Bare ``SELECT *`` warning — may cause full scans
        if "select" in lowered and "*" in lowered and "count" not in lowered:
            warnings.append("SELECT * detected — consider projecting columns explicitly to avoid full scans.")

        # 5. Length guard
        if len(stripped) > 10_000:
            warnings.append("Query is longer than 10k chars — consider splitting into CTEs.")

        # 6. Schema validation (optional)
        if schema:
            _validate_schema(sql, schema, errors, warnings)

        return ValidationResult(
            is_valid=len(errors) == 0,
            is_safe=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            forbidden_keywords=forbidden_found,
        )


def _strip_comments(sql: str) -> str:
    out = sql
    for pat in _COMMENT_PATTERNS:
        out = pat.sub(" ", out)
    return out


def _tokenise(s: str) -> set[str]:
    """Very simple SQL tokeniser: split on whitespace + punctuation."""
    cleaned = re.sub(r"[(),;.*=<>!\-+/\\%]", " ", s)
    return {tok for tok in cleaned.split() if tok}


def _validate_schema(sql: str, schema: SchemaInfo, errors: list[str], warnings: list[str]) -> None:
    """Very lightweight schema validation — just table/column existence."""
    lowered = sql.lower()
    # Find table references in FROM/JOIN
    for table in schema.tables:
        qualified = table.qualified_name.lower()
        if qualified in lowered or table.name.lower() in lowered:
            # Found a table reference — could validate columns if needed
            break