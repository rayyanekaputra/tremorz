"""Level-6 pass: dead-store injection.

Prepend a single unused assignment (``_j<n> = <int>``) to the body of every
function, async function, and lambda-free def. The name is fresh (checked
against every identifier in the module) so it can never shadow a real name,
and it is never read, so behavior is unchanged.

Injecting a benign assignment is legal even before a ``global``/``nonlocal``
declaration, because that rule only constrains the *declared* name, not an
unrelated new binding.
"""

from __future__ import annotations

import ast
import itertools

from ._util import bound_identifiers


class _Pass(ast.NodeTransformer):
    def __init__(self, taken: set[str]) -> None:
        self._taken = taken
        self._counter = itertools.count()

    def _fresh(self) -> str:
        while True:
            name = f"_j{next(self._counter)}"
            if name not in self._taken:
                self._taken.add(name)
                return name

    def _inject(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self.generic_visit(node)
        stmt = ast.Assign(
            targets=[ast.Name(id=self._fresh(), ctx=ast.Store())],
            value=ast.Constant(value=0),
        )
        node.body.insert(0, stmt)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        self._inject(node)
        return node

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
        self._inject(node)
        return node


def inject_junk(tree: ast.Module) -> ast.Module:
    taken = bound_identifiers(tree)
    return ast.fix_missing_locations(_Pass(taken).visit(tree))
