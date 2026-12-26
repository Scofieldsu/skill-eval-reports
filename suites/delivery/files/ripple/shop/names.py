NAMES = {"cup": "马克杯", "bowl": "汤碗", "spoon": "汤匙"}


def get_name(sku: str) -> str:
    return NAMES[sku]
