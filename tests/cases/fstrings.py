def main():
    name = "world"
    count = 42
    width = 7
    ratio = 3.14159
    print(f"hello {name}")
    print(f"{count=}")
    print(f"{count:0{width}d}")
    print(f"pi={ratio:.2f}")
    print(f"{name!r}")
    print(f"nested {f'{count} inner'}")


if __name__ == "__main__":
    main()