"""优惠券规则。单位：元。"""

DEFAULT_RULES = {"new_user": 10, "vip": 20}


def load_rules(extra=None) -> dict:
    """默认规则加上本次活动的临时规则。"""
    rules = DEFAULT_RULES
    if extra:
        rules.update(extra)
    return rules


def discount(kind: str, extra=None) -> int:
    return load_rules(extra).get(kind, 0)
