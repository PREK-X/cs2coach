import math

RIFLE_TIER_THRESHOLD = 2700  # AK-47 price; cheapest rifle-tier weapon, same floor grounded in buy_type_classifier.py


def count_enemies_rifle_tier(enemy_equip_values: list) -> int:
    return sum(
        1 for v in enemy_equip_values
        if v is not None and not math.isnan(v) and v >= RIFLE_TIER_THRESHOLD
    )
