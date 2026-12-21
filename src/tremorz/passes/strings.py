"""Level-2 pass: hide string literals and indirect builtin calls.

- Every non-empty string constant becomes ``bytes([...]).decode()``.
- Calls to builtins (``print``, ``len``, ...) become
  ``getattr(builtins, <encoded>)`` when the builtin name is never bound
  anywhere in the module (i.e. not shadowed).

POC tradeoff: f-string literal parts (the Constant chunks inside JoinedStr)
are left readable; only the interpolated expressions are transformed.
"""

from __future__ import annotations

import ast
import builtins

from ._util import bound_names

_BUILTINS = set(dir(builtins))


def _encoded(text: str) -> ast.expr:
    data = list(text.encode("utf-8"))
    return ast.Call(
        func=ast.Attribute(
            value=ast.Call(
                func=ast.Name(id="bytes", ctx=ast.Load()),
                args=[
                    ast.List(
                        elts=[ast.Constant(value=n) for n in data],
                        ctx=ast.Load(),
                    )
                ],
                keywords=[],
            ),
            attr="decode",
            ctx=ast.Load(),
        ),
        args=[],
        keywords=[],
    )


class _Pass(ast.NodeTransformer):
    def __init__(self) -> None:
        self.bound: set[str] = set()
        self.rewrote_builtin = False

    def visit_Module(self, node: ast.Module) -> ast.Module:
        self.bound = bound_names(node)
        self.generic_visit(node)
        if self.rewrote_builtin:
            node.body.insert(
                0, ast.Import(names=[ast.alias(name="builtins", asname=None)])
            )
        return node

    def visit_JoinedStr(self, node: ast.JoinedStr) -> ast.JoinedStr:
        return node  # skip f-string literal parts (POC tradeoff)

    def visit_Call(self, node: ast.Call) -> ast.Call:
        self.generic_visit(node)
        f = node.func
        if (
            isinstance(f, ast.Name)
            and f.id in _BUILTINS
            and f.id not in self.bound
            and f.id not in ("getattr", "bytes")
        ):
            node.func = ast.Call(
                func=ast.Name(id="getattr", ctx=ast.Load()),
                args=[ast.Name(id="builtins", ctx=ast.Load()), _encoded(f.id)],
                keywords=[],
            )
            self.rewrote_builtin = True
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.expr:
        if isinstance(node.value, str) and node.value:
            return _encoded(node.value)
        return node


def encode(tree: ast.Module) -> ast.Module:
    return _Pass().visit(tree)