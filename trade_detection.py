TRADE_WINDOW_SECONDS = 2.0  # NOT a grounded CS2 constant — assumption, documented in AGENTS.md


def was_traded(
    target_death_tick: int,
    target_killer_steamid: int,
    target_side: str,
    kills_this_round: list,  # each item: dict with "tick", "attacker_steamid", "victim_steamid", "attacker_side"
    tickrate: int,
) -> bool:
    window_ticks = TRADE_WINDOW_SECONDS * tickrate
    for k in kills_this_round:
        if (k["victim_steamid"] == target_killer_steamid
                and k["attacker_side"] == target_side
                and k["tick"] > target_death_tick
                and k["tick"] - target_death_tick <= window_ticks):
            return True
    return False
