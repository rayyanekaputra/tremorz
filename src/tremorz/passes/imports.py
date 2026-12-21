"""Level-7 pass: import-statement indirection.

Rewrites plain imports into ``__import__`` assignments so the module names no
longer appear as ``import`` keywords:

    import os              ->  os = __import__('os')
    import os as o         ->  o = __import__('os')
    from pathlib import P  ->  P = __import__('pathlib', fromlist=['P']).P

Conservative skips (left exactly as written):

- dotted ``import a.b`` forms (binding semantics are subtle);
- star imports and relative imports (``from . import x``);
- everything, if ``__import__`` is shadowed anywhere in the module.

The generated ``__import__`` call and the name strings are further hidden by
the level-2 strings pass, which runs afterwards.
"""

from __future__ import annotations

import ast

from ._util import bound_names


def _import_call(module: str, fromlist: list[str] | None = None) -> ast.Call:
    keywords = []
    if fromlist is not None:
        keywords.append(
            ast.keyword(
                arg="fromlist",
                value=ast.List(
                    elts=[ast.Constant(value=n) for n in fromlist],
                    ctx=ast.Load(),
                ),
            )
        )
    return ast.Call(
        func=ast.Name(id="__import__", ctx=ast.Load()),
        args=[ast.Constant(value=module)],
        keywords=keywords,
    )


def _assign(name: str, value: ast.expr) -> ast.Assign:
    return ast.Assign(targets=[ast.Name(id=name, ctx=ast.Store())], value=value)


class _Pass(ast.NodeTransformer):
    def visit_Import(self, node: ast.Import) -> ast.AST:
        if any("." in a.name for a in node.names):
            return node  # dotted import: leave untouched
        return [
            _assign(a.asname or a.name, _import_call(a.name)) for a in node.names
        ]

    def visit_ImportFrom(self, node: ast.ImportFrom) -> ast.AST:
        if node.level or node.module is None:
            return node  # relative import
        if any(a.name == "*" for a in node.names):
            return node  # star import
        out: list[ast.stmt] = []
        for a in node.names:
            attr = ast.Attribute(
                value=_import_call(node.module, fromlist=[a.name]),
                attr=a.name,
                ctx=ast.Load(),
            )
            out.append(_assign(a.asname or a.name, attr))
        return out


def indirect_imports(tree: ast.Module) -> ast.Module:
    if "__import__" in bound_names(tree):
        return tree
    return ast.fix_missing_locations(_Pass().visit(tree))
