"""Shared, pass-internal AST helpers (not a pass itself)."""

from __future__ import annotations

import ast


def bound_names(tree: ast.Module) -> set[str]:
    """Names that are actually *bound* (assigned/defined/imported) anywhere in
    the module — used to detect builtin shadowing. References alone don't count."""
    ids: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            ids.add(node.id)
        elif isinstance(node, ast.arg):
            ids.add(node.arg)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            ids.add(node.name)
        elif isinstance(node, ast.alias):
            ids.add(node.asname or node.name.split(".")[0])
    return ids


def bound_identifiers(tree: ast.Module) -> set[str]:
    """Every identifier that could collide with a generated name: all names
    used anywhere, argument names, def/class names, attribute names, and
    import aliases."""
    ids: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            ids.add(node.id)
        elif isinstance(node, ast.arg):
            ids.add(node.arg)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            ids.add(node.name)
        elif isinstance(node, ast.Attribute):
            ids.add(node.attr)
        elif isinstance(node, ast.alias):
            ids.add(node.asname or node.name.split(".")[0])
    return ids