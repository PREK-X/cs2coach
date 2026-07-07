def compute_adr_this_round(damages_df, target_steamid: int, round_num: int) -> float:
    """Damage this player dealt to enemies this round (capped per-hit at the
    victim's health at the time -- HLTV/community convention for ADR excludes
    overkill damage and team/self damage).

    Uses dmg_health_real, not dmg_health: verified on real data that dmg_health
    is the RAW uncapped weapon damage (e.g. one taser hit logs dmg_health=500),
    while dmg_health_real is the actual health reduction applied (capped at the
    victim's current health -- confirmed the same taser hit shows
    dmg_health_real=100 when the victim had exactly 100 HP). Team damage and
    self damage (own utility) are excluded via the side check.
    """
    sub = damages_df[
        (damages_df["round_num"] == round_num)
        & (damages_df["attacker_steamid"] == target_steamid)
        & (damages_df["attacker_side"] != damages_df["victim_side"])
        & (damages_df["victim_steamid"] != target_steamid)
    ]
    return float(sub["dmg_health_real"].sum())


def find_first_contact_location(damages_df, target_steamid: int, round_num: int):
    """Project-defined term (no external standard definition found): the
    location of the first damage EXCHANGE WITH AN ENEMY this round involving
    the target, as either attacker or victim -- i.e. the moment/place of the
    player's first real engagement, not necessarily their death. Team damage
    is excluded (an accidental teammate hit isn't enemy contact). Returns the
    place the TARGET was standing at that instant (their own attacker_place if
    they landed the hit, their own victim_place if they took it). Returns None
    if the player had zero damage exchanges with an enemy this round (real
    possibility -- e.g. survived without ever firing near an enemy).
    """
    sub = damages_df[
        (damages_df["round_num"] == round_num)
        & (damages_df["attacker_side"] != damages_df["victim_side"])
        & ((damages_df["attacker_steamid"] == target_steamid) | (damages_df["victim_steamid"] == target_steamid))
    ]
    if sub.empty:
        return None
    first = sub.loc[sub["tick"].idxmin()]
    return first["attacker_place"] if first["attacker_steamid"] == target_steamid else first["victim_place"]
