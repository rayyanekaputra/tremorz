"""Exercises the booleans pass: bool literals in values, identity tests,
defaults, and containers. Identity (`is True`) must keep working."""


def describe(flag: bool = True) -> str:
    if flag is True:
        return "yes"
    if flag is False:
        return "no"
    return "maybe"


def main() -> None:
    print(describe(True), describe(False))
    flags = [True, False, True]
    print(flags, all(flags), any(flags))
    print(True + True + False)  # bool arithmetic -> 2
    mapping = {True: "t", False: "f"}
    print(mapping[1 == 1], mapping[1 == 2])


if __name__ == "__main__":
    main()
