"""Exercises the imports pass: plain import, aliased import, and from-import
with and without an alias. All module-level (function-local imports interact
with name mangling and are kept out of this case on purpose)."""

import math
import json as j
from collections import Counter
from functools import reduce as fold


def main() -> None:
    print(math.gcd(24, 36))
    print(j.dumps({"a": 1}, sort_keys=True))
    print(Counter("mississippi")["s"])
    print(fold(lambda a, b: a + b, [1, 2, 3, 4], 0))


if __name__ == "__main__":
    main()
