class Greeter:
    greeting = "Hi"

    def __init__(self, name):
        self.name = name

    def greet(self):
        return f"{self.greeting}, {self.name}!"


class Counter:
    def __init__(self):
        self.count = 0

    def bump(self):
        self.count += 1
        return self.count


def main():
    greeter = Greeter("World")
    print(greeter.greet())
    counter = Counter()
    print(counter.bump(), counter.bump())
    print(Greeter.greeting)


if __name__ == "__main__":
    main()