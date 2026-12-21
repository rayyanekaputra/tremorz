"""Level-8 pass: string splitting.

Every ``str`` literal of length >= 2 is split into a left-associative
concatenation of its individual characters (``"ab"`` -> ``"a" + "b"``). Runs
*before* the level-2 strings pass, which then byte-encodes each piece.

Skips (behavior- and syntax-preserving):

- f-string literal parts (``JoinedStr`` is not descended into);
- ``bytes`` constants and strings shorter than 2;
- strings inside ``match`` patterns, where only constant patterns are legal.

Splitting at character boundaries is always safe: Python indexes ``str`` by
code point, and concatenation reproduces the exact value.
"""

from __future__ import annotations

import ast


def _split(text: str) -> ast.expr:
    node: ast.expr = ast.Constant(value=text[0])
    for ch in text[1:]:
        node = ast.BinOp(left=node, op=ast.Add(), right=ast.Constant(value=ch))
    return node


class _Pass(ast.NodeTransformer):
    def visit_JoinedStr(self, node: ast.JoinedStr) -> ast.JoinedStr:
        return node  # don't touch f-string literal parts

    def visit_Match(self, node: ast.Match) -> ast.AST:
        node.subject = self.visit(node.subject)
        for case in node.cases:
            if case.guard is not None:
                case.guard = self.visit(case.guard)
            case.body = [self.visit(s) for s in case.body]
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.expr:
        if type(node.value) is str and len(node.value) >= 2:
            return _split(node.value)
        return node


def split_strings(tree: ast.Module) -> ast.Module:
    return ast.fix_missing_locations(_Pass().visit(tree))
