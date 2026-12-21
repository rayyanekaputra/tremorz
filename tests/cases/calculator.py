"""A small deterministic calculator — a test case for the obfuscator.

No input(): it drives itself with a fixed program so stdout is stable and
verify.py can diff before/after.
"""


class Calculator:
    def __init__(self) -> None:
        self.acc: float = 0.0
        self.history: list[str] = []

    def _record(self, op: str, value: float) -> float:
        self.history.append(f"{op} {value} -> {self.acc}")
        return self.acc

    def add(self, value: float) -> float:
        self.acc += value
        return self._record("add", value)

    def sub(self, value: float) -> float:
        self.acc -= value
        return self._record("sub", value)

    def mul(self, value: float) -> float:
        self.acc *= value
        return self._record("mul", value)

    def div(self, value: float) -> float:
        if value == 0:
            raise ZeroDivisionError("division by zero")
        self.acc /= value
        return self._record("div", value)

    def clear(self) -> float:
        self.acc = 0.0
        return self._record("clear", 0.0)


OPS = {
    "+": Calculator.add,
    "-": Calculator.sub,
    "*": Calculator.mul,
    "/": Calculator.div,
}


def run_program(steps: list[tuple[str, float]]) -> float:
    calc = Calculator()
    for op, value in steps:
        OPS[op](calc, value)
    return calc.acc


def main() -> None:
    program = [("+", 10), ("*", 3), ("-", 5), ("/", 5)]
    result = run_program(program)
    print(f"result = {result}")

    calc = Calculator()
    for n in range(1, 6):
        calc.add(n)
    print(f"sum 1..5 = {calc.acc}")
    for line in calc.history:
        print(line)

    try:
        calc.div(0)
    except ZeroDivisionError as exc:
        print(f"caught: {exc}")


if __name__ == "__main__":
    main()
