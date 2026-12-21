"""Level-9 pass: unreachable-branch injection.

Prepend ``if (): _b<n> = 0`` to each function body. The empty tuple is always
falsy, so the branch never executes and behavior is unchanged; it only adds
noise for a human reader. The injected name is fresh (checked against every
identifier in the module) so it cannot shadow anything.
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
            name = f"_b{next(self._counter)}"
            if name not in self._taken:
                self._taken.add(name)
                return name

    def _inject(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self.generic_visit(node)
        dead = ast.If(
            test=ast.Tuple(elts=[], ctx=ast.Load()),
            body=[
                ast.Assign(
                    targets=[ast.Name(id=self._fresh(), ctx=ast.Store())],
                    value=ast.Constant(value=0),
                )
            ],
            orelse=[],
        )
        node.body.insert(0, dead)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        self._inject(node)
        return node

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
        self._inject(node)
        return node


def inject_branches(tree: ast.Module) -> ast.Module:
    taken = bound_identifiers(tree)
    return ast.fix_missing_locations(_Pass(taken).visit(tree))
