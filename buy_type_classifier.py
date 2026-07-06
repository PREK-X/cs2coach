from round_facts import BuyType

FULL_BUY_THRESHOLD = 4800   # CT minimum: M4A4 + vest+helmet + kit + smoke; side-unaware (T = $4000)
FULL_EQUIP_THRESHOLD = 4000  # AK/M4 + vest+helmet + 1 utility


def classify_buy_type(
    is_pistol_round: bool,
    money_start: int,
    round_start_equip_value: int,
    cash_spent: int,
    equip_value: int,
) -> BuyType:
    if is_pistol_round:
        return "pistol"

    if equip_value >= FULL_EQUIP_THRESHOLD:
        return "full"

    if (cash_spent < 500
            and round_start_equip_value < 1000
            and money_start < FULL_BUY_THRESHOLD):
        return "save"

    if (cash_spent < 1500
            and round_start_equip_value < 1000
            and money_start < FULL_BUY_THRESHOLD):
        return "eco"

    return "underbuy"


def no_purchase_activity(cash_spent: int, money_start: int, round_start_equip_value: int) -> bool:
    return cash_spent == 0 and money_start >= FULL_BUY_THRESHOLD and round_start_equip_value < 1000
