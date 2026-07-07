def count_utility_thrown(grenades_df, target_steamid: int, round_num: int) -> int:
    """Counts distinct grenade-throw events for one player in one round.

    demo.grenades logs TWO phases per grenade under DIFFERENT entity_ids: a
    "held" phase (grenade_type e.g. CHEGrenade -- equipped, not yet thrown;
    verified this can span many rounds if the player survives and never
    throws it, since unused nades carry over between rounds) and a
    "*Projectile" phase (e.g. CHEGrenadeProjectile -- created only once the
    grenade is actually released). A held-only entity is a grenade that was
    bought/carried and NEVER thrown -- counting it would make a player who
    bought utility and sat on it look like they used it, which defeats the
    point of a rule that flags unused utility. Only Projectile-suffix rows
    count. Incendiary throws are logged under the shared CMolotovProjectile
    type (same underlying engine entity as molotov, confirmed by same-round
    thrower matching) -- the suffix match on grenade_type catches these too.

    entity_id is a small recycled slot ID, reused across rounds and across
    different throwers within the same round. Grouping by (round_num,
    entity_id, thrower_steamid) neutralizes this: verified on both demo files
    that no such group spans a tick gap over 1000 (~8s, longer than any
    projectile's flight time), so it never conflates two separate throws that
    happened to land on the same recycled entity_id.
    """
    sub = grenades_df[
        (grenades_df["round_num"] == round_num)
        & (grenades_df["thrower_steamid"] == target_steamid)
        & (grenades_df["grenade_type"].str.endswith("Projectile"))
    ]
    return sub["entity_id"].nunique()
