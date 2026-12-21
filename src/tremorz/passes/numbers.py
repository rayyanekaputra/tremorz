"""Level-4 pass: integer literal obfuscation.

Every non-negative ``int`` literal ``n`` becomes ``(n ^ k) ^ k`` as an AST
``BinOp`` with a per-value mask ``k``. XOR round-trips exactly for any
non-negative integer, so the value is preserved in every context.

Conservative skips (``when in doubt, don't rewrite``):

- ``bool`` constants (``True``/``False`` are ``int`` subclasses) — left for the
  booleans pass; rewriting them here would turn a bool into a plain int.
- integers inside ``match`` patterns, where only literal/constant patterns are
  syntactically legal.

The pass builds its replacement nodes directly and does not revisit them, so
it never recurses on its own output.
"""

from __future__ import annotations

import ast


def _mask(n: int) -> int:
    # A nonzero mask keyed to the value, so identical literals don't all share
    # one obvious constant. Range chosen to stay small but never zero.
    return (n * 2654435761 + 0x9E3779B1) % 251 + 5


def _encoded(n: int) -> ast.expr:
    k = _mask(n)
    return ast.BinOp(
        left=ast.Constant(value=n ^ k),
        op=ast.BitXor(),
        right=ast.Constant(value=k),
    )


class _Pass(ast.NodeTransformer):
    def visit_Match(self, node: ast.Match) -> ast.AST:
        # Rewrite the subject, guards, and case bodies, but never the patterns.
        node.subject = self.visit(node.subject)
        for case in node.cases:
            if case.guard is not None:
                case.guard = self.visit(case.guard)
            case.body = [self.visit(s) for s in case.body]
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.expr:
        v = node.value
        if type(v) is int and v >= 0:
            return _encoded(v)
        return node


def obfuscate_numbers(tree: ast.Module) -> ast.Module:
    return ast.fix_missing_locations(_Pass().visit(tree))
