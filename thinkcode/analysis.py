"""Static analysis of the learner's buffer (Edge tier)."""
from __future__ import annotations

import ast
import io

from pyflakes.api import check
from pyflakes.reporter import Reporter


def structural_summary(src: str) -> dict:
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return {"parses": False, "syntax_error": f"line {e.lineno}: {e.msg}"}
    funcs = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    depth = 0

    def walk(n, d):
        nonlocal depth
        depth = max(depth, d)
        for c in ast.iter_child_nodes(n):
            walk(c, d + isinstance(c, (ast.For, ast.While, ast.If, ast.With, ast.Try)))
    walk(tree, 0)
    return {"parses": True, "functions": funcs, "control_depth": depth,
            "n_nodes": sum(1 for _ in ast.walk(tree))}


def diagnostics(src: str) -> list[str]:
    out, err = io.StringIO(), io.StringIO()
    check(src, "buffer.py", Reporter(out, err))
    return [l for l in (out.getvalue() + err.getvalue()).splitlines() if l.strip()]


def ast_diff(prev: str, cur: str) -> list[str]:
    """Names of top-level functions whose AST changed between two states."""
    def bodies(s):
        try:
            t = ast.parse(s)
        except SyntaxError:
            return {}
        return {n.name: ast.dump(n) for n in t.body if isinstance(n, ast.FunctionDef)}
    a, b = bodies(prev), bodies(cur)
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def analyse(src: str, prev: str = "") -> dict:
    return {"summary": structural_summary(src), "diagnostics": diagnostics(src),
            "changed": ast_diff(prev, src)}
