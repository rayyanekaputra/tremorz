def boom():
    return 1 / 0


def handler():
    try:
        boom()
    except ZeroDivisionError as exc:
        frame = exc.__traceback__.tb_next.tb_frame.f_code.co_name
        print(type(exc).__name__, frame)
        print(exc.args[0])


if __name__ == "__main__":
    handler()