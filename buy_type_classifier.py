from round_facts import BuyType


def classify_buy_type(
    is_pistol_round: bool,
    money_start: int,
    round_start_equip_value: int,
    cash_spent: int,
    equip_value: int,
) -> BuyType:
    # CHECK 1
    if is_pistol_round:
        return "pistol"

    # CHECK 2
    if equip_value >= 4000:
        return "full"

    total_committed = cash_spent + round_start_equip_value

    # CHECK 3
    if total_committed < 500:
        return "save"

    # CHECK 4
    if total_committed < 1500:
        return "eco"

    # CHECK 5 — explicit force, not a catch-all
    if (
        money_start < 4500
        and cash_spent >= 1500
        and cash_spent >= money_start * 0.60
        and equip_value < 4000
    ):
        return "force"

    # CHECK 6
    if money_start >= 4500:
        return "half"

    # CHECK 7
    return "unclassified"
