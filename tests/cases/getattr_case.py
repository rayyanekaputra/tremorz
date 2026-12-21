class Obj:
    def __init__(self):
        self.field = "magic"


def main():
    obj = Obj()
    field = 99
    print(getattr(obj, "field"), field)
    key = "upper"
    print(getattr("shout", key)())


if __name__ == "__main__":
    main()