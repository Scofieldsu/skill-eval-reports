def percent_off(amount: int, percent: int) -> int:
    """打折券：返回减掉的金额，单位分。"""
    if not 0 <= percent <= 100:
        raise ValueError("折扣要在 0 到 100 之间")
    return amount * percent // 100
