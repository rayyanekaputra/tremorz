"""a tiny script to obfuscate."""


def greet(name, times=3):
    message = f"hello, {name}!"
    for _ in range(times):
        print(message)


if __name__ == "__main__":
    greet("world")
