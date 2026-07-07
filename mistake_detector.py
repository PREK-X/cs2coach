from round_facts import RoundFacts

RIFLE_FLOOR = {"T": 1800, "CT": 2900}  # Galil AR (T) / M4A1-S (CT) -- cheapest rifle per side


def force_buy_low_odds(facts: RoundFacts):
    if facts.is_last_round_of_half:
        return None
    if facts.buy_type != "underbuy":
        return None
    if facts.money_start >= RIFLE_FLOOR[facts.target_side]:
        return None
    return {
        "code": "FORCE_BUY_LOW_ODDS",
        "round_number": facts.round_number,
        "severity": "warn",
        "evidence": f"${facts.money_start} vs {facts.target_side} rifle floor ${RIFLE_FLOOR[facts.target_side]}",
    }


def no_utility_on_full_buy(facts: RoundFacts):
    if facts.buy_type != "full":
        return None
    if facts.utility_thrown > 0:
        return None
    return {
        "code": "NO_UTILITY_ON_FULL_BUY",
        "round_number": facts.round_number,
        "severity": "warn",
        "evidence": f"full buy (equip=${facts.equip_value}) but 0 grenades thrown",
    }


def died_untraded_entry(facts: RoundFacts):
    if facts.survived:
        return None
    if not facts.is_entry_death:
        return None
    if facts.was_traded:
        return None
    return {
        "code": "DIED_UNTRADED_ENTRY",
        "round_number": facts.round_number,
        "severity": "high",
        "evidence": f"first death on team this round, untraded (location={facts.first_contact_location})",
    }
