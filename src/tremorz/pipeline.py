"""Pass orchestration.

Fixed pass order (do not reorder without updating tests + AGENTS.md):

1. ``minify``    strip docstrings (comments vanish via unparse)   level >= 1
2. ``mangle``    rename function/lambda/comp locals                level >= 1
3. ``strings``   encode string literals + indirect builtin calls   level >= 2
4. ``exec_wrap`` single exec/compile layer                        level == 3

Each pass takes an ``ast.Module`` and returns a clean one; no pass relies on
another pass's internals.
"""

from __future__ import annotations

import ast

from .passes import exec_wrap, mangle, minify, strings

LEVELS = (1, 2, 3)


def obfuscate(tree: ast.Module, level: int = 1) -> ast.Module:
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}, got {level!r}")
    tree = minify.strip_docstrings(tree)
    tree = mangle.rename_locals(tree)
    if level >= 2:
        tree = strings.encode(tree)
    if level >= 3:
        tree = exec_wrap.wrap_exec(tree)
    return tree


def obfuscate_source(source: str, level: int = 1) -> str:
    tree = ast.parse(source)
    tree = obfuscate(tree, level)
    return ast.unparse(tree)