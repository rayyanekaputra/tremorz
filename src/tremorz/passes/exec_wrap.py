"""Level-3 pass: wrap the whole program in a single exec/compile layer.

The unparsed (already obfuscated) source is encoded as a byte list and
emitted as::

    exec(compile(bytes([...]), __file__, 'exec'), globals())

Passing ``globals()`` keeps ``__name__ == "__main__"`` working when the file
is run as a script, and compiling with ``__file__`` keeps traceback file
names and ``__file__`` reads intact. (Line numbers inside tracebacks will
still shift — that is accepted at level 3.)
"""

from __future__ import annotations

import ast


def wrap_exec(tree: ast.Module, depth: int = 1) -> ast.Module:
    """Wrap ``depth`` times. ``depth=1`` is the level-3 single layer; higher
    depths re-wrap the already-wrapped source for extra onion layers."""
    for _ in range(max(1, depth)):
        src = ast.unparse(tree)
        payload = list(src.encode("utf-8"))
        wrapper = f"exec(compile(bytes({payload!r}), __file__, 'exec'), globals())"
        tree = ast.parse(wrapper)
    return tree