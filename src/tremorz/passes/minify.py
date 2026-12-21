"""Level-1 pass: minify-style cleanup.

Comments are not represented in the AST, so they vanish for free once we
unparse. Docstrings are the only remaining "readability" payload, so this
pass removes them. Asserts are kept (POC decision: semantics-preserving
above all).
"""

from __future__ import annotations

import ast

_DOC_HOSTS = (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def _is_docstring(stmt: ast.stmt) -> bool:
    return (
        isinstance(stmt, ast.Expr)
        and isinstance(stmt.value, ast.Constant)
        and isinstance(stmt.value.value, str)
    )


def strip_docstrings(tree: ast.Module) -> ast.Module:
    for node in ast.walk(tree):
        if isinstance(node, _DOC_HOSTS):
            if node.body and _is_docstring(node.body[0]):
                node.body.pop(0)
                if not node.body:
                    node.body.append(ast.Pass())
    return tree