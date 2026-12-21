"""Exercises the numbers pass: ints in many positions, including negatives,
dict keys, defaults, and (deliberately) a match statement whose patterns must
stay literal."""


def classify(code: int = 200) -> str:
    match code:
        case 200:
            return "ok"
        case 404 | 500:
            return "error"
        case _:
            return "other"


def main() -> None:
    nums = [0, 1, 2, 10, 255, 1000, -7]
    print(sum(nums))
    print([n * 3 for n in nums])
    table = {1: "one", 2: "two", 42: "answer"}
    for k in (1, 2, 42):
        print(k, table[k])
    print(2 ** 10, 100 // 7, 100 % 7)
    print(classify(200), classify(404), classify(1))
    print(-5, abs(-5), 5 - 8)


if __name__ == "__main__":
    main()
