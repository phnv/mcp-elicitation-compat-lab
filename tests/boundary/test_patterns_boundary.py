"""AST/import boundary test enforcing ADR-0008 and ADR-0013.

`confirm_patterns` must remain reusable for Dayo Notes Writer:
- imports nothing from `lab`
- imports no `logging`
- imports no client-specific or MCP server probe modules
"""

from __future__ import annotations

import ast
from pathlib import Path

PATTERNS_ROOT = Path(__file__).resolve().parents[2] / "src" / "confirm_patterns"
FORBIDDEN_TOP_LEVEL = {
    "lab",
    "logging",
    "mcp",
    "starlette",
    "uvicorn",
    "httpx",
    "httpx2",
    "anthropic",
    "openai",
    "langchain",
    "langgraph",
}


def _imported_roots(tree: ast.AST) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def test_confirm_patterns_has_clean_import_boundary() -> None:
    py_files = sorted(PATTERNS_ROOT.rglob("*.py"))
    assert py_files, f"No Python files found under {PATTERNS_ROOT}"

    violations: list[str] = []
    for path in py_files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        bad = _imported_roots(tree) & FORBIDDEN_TOP_LEVEL
        if bad:
            violations.append(f"{path.name}: forbidden imports {sorted(bad)}")

    assert not violations, "; ".join(violations)
