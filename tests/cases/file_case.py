from pathlib import Path


def main():
    here = Path(__file__)
    print(here.name)
    print(here.suffix)


if __name__ == "__main__":
    main()