"""계산기 예제 — Git 안전벨트와 Stop 훅 실습용."""


def add(a, b):
    return a + b


def sub(a, b):
    return a - b


def div(a, b):
    if b == 0:
        raise ValueError("0으로 나눌 수 없습니다")
    return a / b
