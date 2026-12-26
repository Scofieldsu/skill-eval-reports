"""金额换算。内部一律用「分」计算。"""


def to_cents(amount) -> int:
    """把 "12.34" 这样的金额换成分。"""
    return int(float(amount) * 100)


def format_cents(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"
