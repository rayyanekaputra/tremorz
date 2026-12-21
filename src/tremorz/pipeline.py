"""Pass orchestration.

Fixed pass order (do not reorder without updating tests + AGENTS.md). Each
entry lists the pass and the minimum ``--level`` that enables it:

1.  ``minify``     strip docstrings (comments vanish via unparse)   level >= 1
2.  ``mangle``     rename function/lambda/comp locals               level >= 1
3.  ``strsplit``   split string literals into char concatenations   level >= 8
4.  ``booleans``   True/False -> comparisons                        level >= 5
5.  ``numbers``    int literals -> XOR arithmetic                   level >= 4
6.  ``imports``    import x -> __import__ assignments                level >= 7
7.  ``strings``    encode string literals + indirect builtin calls  level >= 2
8.  ``junk``       dead-store local per function                    level >= 6
9.  ``branches``   unreachable branch per function                  level >= 9
10. ``exec_wrap``  exec/compile layering                            level >= 3
                   (two layers at level 10)

Ordering rationale:
- ``strsplit``/``booleans``/``numbers``/``imports`` run before ``strings`` so the
  literals and names they create are themselves byte-encoded by ``strings``.
- ``numbers`` runs before ``strings`` so it never obfuscates the integer byte
  lists that ``strings`` emits.
- ``junk``/``branches`` run after mangle so their injected names coexist with
  the renamed locals; ``exec_wrap`` is always last.

Each pass takes an ``ast.Module`` and returns a clean one; no pass relies on
another pass's internals.
"""

from __future__ import annotations

import ast

from .passes import (
    booleans,
    branches,
    exec_wrap,
    imports,
    junk,
    mangle,
    minify,
    numbers,
    strings,
    strsplit,
)
from .passes._namewords import THEMES

LEVELS = tuple(range(1, 11))
FUNCTION_NAME_THEMES = ("default", *THEMES.keys())


def obfuscate(
    tree: ast.Module, level: int = 1, function_names: str = "default"
) -> ast.Module:
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}, got {level!r}")
    if function_names not in FUNCTION_NAME_THEMES:
        raise ValueError(
            f"function_names must be one of {FUNCTION_NAME_THEMES}, "
            f"got {function_names!r}"
        )

    vocab = None if function_names == "default" else list(THEMES[function_names])

    tree = minify.strip_docstrings(tree)
    tree = mangle.rename_locals(tree, vocab)
    if level >= 8:
        tree = strsplit.split_strings(tree)
    if level >= 5:
        tree = booleans.hide_booleans(tree)
    if level >= 4:
        tree = numbers.obfuscate_numbers(tree)
    if level >= 7:
        tree = imports.indirect_imports(tree)
    if level >= 2:
        tree = strings.encode(tree)
    if level >= 6:
        tree = junk.inject_junk(tree)
    if level >= 9:
        tree = branches.inject_branches(tree)
    if level >= 3:
        tree = exec_wrap.wrap_exec(tree, depth=2 if level >= 10 else 1)
    return tree


def obfuscate_source(
    source: str, level: int = 1, function_names: str = "default"
) -> str:
    tree = ast.parse(source)
    tree = obfuscate(tree, level, function_names)
    return ast.unparse(tree)
