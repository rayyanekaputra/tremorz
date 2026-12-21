"""CLI: tremorz <input.py> -o <output.py> [--level N] [--function-names THEME].

The help menu is colorized when stdout is a TTY (honoring NO_COLOR /
FORCE_COLOR / --no-color). Color is cosmetic only; disabling it never changes
behavior or the information shown.
"""

from __future__ import annotations

import argparse
import inspect
import os
import sys
from pathlib import Path

from .pipeline import FUNCTION_NAME_THEMES, LEVELS, obfuscate_source
from .passes._namewords import THEMES

# -- color helpers ----------------------------------------------------------

_CODES = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
}


def _color_enabled(no_color_flag: bool) -> bool:
    if no_color_flag or os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return sys.stdout.isatty()


class _Paint:
    """Tiny colorizer; when disabled, ``c()`` returns the text unchanged."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def c(self, text: str, *names: str) -> str:
        if not self.enabled:
            return text
        prefix = "".join(_CODES[n] for n in names)
        return f"{prefix}{text}{_CODES['reset']}"


# -- level / theme metadata (single source for help text) -------------------

# (level, short label, what the pass adds)
_LEVEL_INFO: list[tuple[int, str, str]] = [
    (1, "minify + mangle", "strip docstrings/comments, rename local names"),
    (2, "strings", "byte-encode string literals, indirect builtin calls"),
    (3, "exec layer", "wrap the whole program in one exec/compile line"),
    (4, "numbers", "rewrite int literals as XOR arithmetic"),
    (5, "booleans", "hide True/False as comparisons (1==1 / 1!=1)"),
    (6, "junk", "inject one unused dead-store local per function"),
    (7, "imports", "turn 'import x' into __import__ assignments"),
    (8, "strsplit", "split string literals into char concatenations"),
    (9, "branches", "inject one unreachable branch per function"),
    (10, "double exec", "wrap a second exec/compile layer around level 3"),
]


def _build_epilog(paint: _Paint) -> str:
    c = paint.c
    lines: list[str] = []

    lines.append(c("LEVELS", "bold", "cyan") + c("  (each adds to the ones below it; 1-3 keep POC semantics)", "dim"))
    for lvl, label, desc in _LEVEL_INFO:
        num = c(f"{lvl:>2}", "bold", "yellow")
        name = c(f"{label:<16}", "green")
        lines.append(f"  {num}  {name} {desc}")
    lines.append(
        c("      note:", "dim")
        + c(" exec-wrapping applies at every level >= 3, so 4-9 also emit one", "dim")
    )
    lines.append(c("            opaque line whose embedded source carries the extra passes.", "dim"))
    lines.append("")

    lines.append(c("NAME THEMES", "bold", "cyan") + c("  (--function-names)", "dim"))
    default = c("default", "green")
    lines.append(f"  {default:<24} boring but safe: _t1, _t2, _t3, ...")
    for theme, words in THEMES.items():
        sample = ", ".join(words[:3]) + ", ..."
        lines.append(f"  {c(theme, 'green'):<24} {sample}")
    lines.append("")

    lines.append(c("EXAMPLES", "bold", "cyan"))
    ex = [
        ("tremorz app.py -o out.py", "level 1, the minifier heritage"),
        ("tremorz app.py -o out.py --level 10", "everything, double-wrapped"),
        ("tremorz app.py -o out.py --level 1 --function-names dogs", "def f(corgi): ..."),
    ]
    for cmd, note in ex:
        lines.append(f"  {c('$', 'dim')} {c(cmd, 'magenta')}")
        lines.append(f"      {c(note, 'dim')}")
    lines.append("")

    lines.append(
        c("Reminder:", "bold", "yellow")
        + " output is behavior-preserving (same stdout + exit code), not"
    )
    lines.append("tamper-proof. The adversary is a human reading the file.")
    return "\n".join(lines)


class _HelpFormatter(argparse.RawDescriptionHelpFormatter):
    """Raw epilog/description (we pre-format them) + roomier option column."""

    def __init__(self, prog: str) -> None:
        super().__init__(prog, max_help_position=28)


def _build_parser(paint: _Paint) -> argparse.ArgumentParser:
    c = paint.c
    title = c("tremorz", "bold", "magenta")
    description = (
        f"{title} {c('— minify-inspired Python obfuscator (POC)', 'bold')}\n"
        f"{c('Runs semantics-preserving AST transforms so a script becomes', 'dim')}\n"
        f"{c('unreadable to a casual reader. Stdlib-only at runtime.', 'dim')}"
    )

    kwargs = dict(
        prog="tremorz",
        description=description,
        epilog=_build_epilog(paint),
        formatter_class=_HelpFormatter,
        add_help=False,
    )
    # Python 3.14+ argparse colorizes usage/options itself; keep it in step with
    # our own --no-color / NO_COLOR decision. Older versions lack the kwarg.
    if "color" in inspect.signature(argparse.ArgumentParser).parameters:
        kwargs["color"] = paint.enabled
    parser = argparse.ArgumentParser(**kwargs)

    pos = parser.add_argument_group(c("positional arguments", "bold", "cyan"))
    pos.add_argument(
        "input",
        type=Path,
        help="path to the .py source file to obfuscate (read as UTF-8 text)",
    )

    req = parser.add_argument_group(c("required options", "bold", "cyan"))
    req.add_argument(
        "-o",
        "--output",
        type=Path,
        required=True,
        metavar="FILE",
        help="where to write the obfuscated .py (overwritten if it exists)",
    )

    opt = parser.add_argument_group(c("obfuscation options", "bold", "cyan"))
    opt.add_argument(
        "--level",
        type=int,
        choices=list(LEVELS),
        default=1,
        metavar="1..10",
        help=(
            "how hard to obfuscate; higher stacks more passes "
            "(default: %(default)s). See LEVELS below for what each one adds."
        ),
    )
    opt.add_argument(
        "--function-names",
        choices=list(FUNCTION_NAME_THEMES),
        default="default",
        metavar="THEME",
        help=(
            "vocabulary for mangled local names: %(choices)s "
            "(default: %(default)s). Purely cosmetic. See NAME THEMES below."
        ),
    )

    misc = parser.add_argument_group(c("other", "bold", "cyan"))
    misc.add_argument(
        "--no-color",
        action="store_true",
        help="disable colored help/output (also honors NO_COLOR / FORCE_COLOR)",
    )
    misc.add_argument(
        "-h",
        "--help",
        action="help",
        help="show this help message and exit",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    # --no-color / NO_COLOR must take effect before the help text is built,
    # so peek at the raw args first.
    raw = sys.argv[1:] if argv is None else argv
    paint = _Paint(_color_enabled("--no-color" in raw))

    parser = _build_parser(paint)
    args = parser.parse_args(argv)

    try:
        source = args.input.read_text()
    except OSError as exc:
        print(paint.c(f"tremorz: cannot read {args.input}: {exc}", "red"), file=sys.stderr)
        return 1

    try:
        result = obfuscate_source(source, args.level, args.function_names)
    except SyntaxError as exc:
        print(
            paint.c(f"tremorz: cannot parse {args.input}: {exc}", "red"),
            file=sys.stderr,
        )
        return 1

    args.output.write_text(result + "\n")
    stats = paint.c(
        f"(level {args.level}, {len(source)} -> {len(result)} chars)", "dim"
    )
    print(
        f"{paint.c('obfuscated', 'green')} {args.input} {paint.c('->', 'dim')} "
        f"{paint.c(str(args.output), 'cyan')} {stats}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
