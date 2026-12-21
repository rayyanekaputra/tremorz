import sys


def entry():
    print("guard works", sys.argv[0])
    print("module name", __name__)


if __name__ == "__main__":
    entry()