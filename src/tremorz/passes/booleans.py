"""Level-5 pass: boolean literal hiding.

``True``  -> ``1 == 1``
``False`` -> ``1 != 1``

Both produce the genuine ``bool`` singletons, so identity tests (``x is True``)
and every other use keep working. ``match`` ``case True:`` uses an
``ast.MatchSingleton`` (a raw value, not a ``Constant`` node), so it is never
visited here.
"""

from __future__ import annotations

import ast


def _cmp(op: ast.cmpop) -> ast.expr:
    return ast.Compare(
        left=ast.Constant(value=1),
        ops=[op],
        comparators=[ast.Constant(value=1)],
    )


class _Pass(ast.NodeTransformer):
    def visit_Constant(self, node: ast.Constant) -> ast.expr:
        if node.value is True:
            return _cmp(ast.Eq())
        if node.value is False:
            return _cmp(ast.NotEq())
        return node


def hide_booleans(tree: ast.Module) -> ast.Module:
    return ast.fix_missing_locations(_Pass().visit(tree))
