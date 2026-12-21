"""CLI: tremorz <input.py> -o <output.py> --level <1|2|3>."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .pipeline import FUNCTION_NAME_THEMES, LEVELS, obfuscate_source


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tremorz",
        description="Minify-inspired Python obfuscator (POC).",
    )
    parser.add_argument("input", type=Path, help="source file to obfuscate")
    parser.add_argument("-o", "--output", type=Path, required=True, help="output file")
    parser.add_argument(
        "--level",
        type=int,
        choices=list(LEVELS),
        default=1,
        help=(
            "1=minify+mangle, 2=+strings, 3=+exec layer, 4=+numbers, "
            "5=+booleans, 6=+junk, 7=+imports, 8=+strsplit, 9=+branches, "
            "10=+double exec layer"
        ),
    )
    parser.add_argument(
        "--function-names",
        choices=list(FUNCTION_NAME_THEMES),
        default="default",
        help="themed mangled names, e.g. food or dogs (default: _t1, _t2, ...)",
    )
    args = parser.parse_args(argv)

    source = args.input.read_text()
    try:
        result = obfuscate_source(source, args.level, args.function_names)
    except SyntaxError as exc:
        print(f"tremorz: cannot parse {args.input}: {exc}", file=sys.stderr)
        return 1

    args.output.write_text(result + "\n")
    print(
        f"obfuscated {args.input} -> {args.output} "
        f"(level {args.level}, {len(source)} -> {len(result)} chars)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())