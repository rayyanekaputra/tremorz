def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


def add(a, b=10):
    total = a + b
    return total


def make_counter():
    count = 0

    def bump():
        nonlocal count
        count += 1
        return count

    return bump


def main():
    result = [fib(i) for i in range(10)]
    squares = [x * x for x in range(5) if x % 2 == 0]
    value = 5
    while value > 0:
        value -= 1
    y = 0
    for item in (1, 2, 3):
        y += item
    print(add(a=result[5], b=squares[1]))
    counter = make_counter()
    print(counter(), counter(), counter())
    print(result, squares, y)
    if (n := 10) > 5:
        print("walrus", n)


if __name__ == "__main__":
    main()