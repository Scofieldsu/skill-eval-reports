LOW = 5


def is_low(count: int) -> bool:
    """库存少于这个数就要提醒补货。"""
    return count < LOW
