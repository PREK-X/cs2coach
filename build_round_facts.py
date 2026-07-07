import math

from awpy import Demo

from round_facts import RoundFacts
from buy_type_classifier import classify_buy_type, no_purchase_activity
from enemy_threat import count_enemies_rifle_tier
from trade_detection import was_traded, TRADE_WINDOW_SECONDS
from entry_death import is_entry_death
from utility_extraction import count_utility_thrown


def _snap_at(df, tick, field):
    row = df[df["tick"] == tick]
    if row.empty:
        row = df.iloc[(df["tick"] - tick).abs().argsort()[:1]]
    return row.set_index("steamid")[field]


def _robust_value(df, sid, tick, field, round_start_tick, round_end_tick):
    """Falls back to this specific player's nearest valid tick for `field` if the
    global nearest-tick snapshot landed on a NaN (parser lag right at round boundaries,
    confirmed on Spectre round 7 / LUFFY round 3 -- see AGENTS.md). Bounded to THIS
    round's tick range -- without this bound, a player whose data is permanently NaN
    for the rest of the match (e.g. dls.amirkm rounds 10-21) silently gets a stale
    value from an earlier round instead of being correctly treated as unrecoverable.
    Returns None if no valid value exists within this round."""
    sub = df[(df["steamid"] == sid) & df["tick"].between(round_start_tick, round_end_tick) & df[field].notna()]
    if sub.empty:
        return None
    idx = (sub["tick"] - tick).abs().idxmin()
    return sub.loc[idx, field]


def _is_nan(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


def _traded_a_teammate(sid, round_kills, teammate_death_events, tickrate):
    """Mirror of was_traded: did this player's kill avenge a teammate's death?
    Reuses the same TRADE_WINDOW_SECONDS, no new threshold introduced."""
    window_ticks = TRADE_WINDOW_SECONDS * tickrate
    my_kills = round_kills[round_kills["attacker_steamid"] == sid]
    for _, k in my_kills.iterrows():
        for (teammate_death_tick, teammate_killer_sid) in teammate_death_events:
            if (k["victim_steamid"] == teammate_killer_sid
                    and k["tick"] > teammate_death_tick
                    and k["tick"] - teammate_death_tick <= window_ticks):
                return True
    return False


def build_round_facts(demo_path: str, target_steamid: int) -> list:
    demo = Demo(demo_path)
    demo.parse()

    ticks = demo.parse_ticks(
        ["balance", "team_num", "current_equip_value", "round_start_equip_value"]
    ).to_pandas()
    rounds = demo.rounds.to_pandas()
    kills = demo.kills.to_pandas()
    grenades = demo.grenades.to_pandas()
    tickrate = demo.tickrate

    facts_list = []

    for _, r in rounds.iterrows():
        rnum = int(r["round_num"])
        start_tick = int(r["start"])
        freeze_tick = int(r["freeze_end"])
        round_end_tick = int(r["end"])
        is_pistol = rnum in (1, 13)
        is_last_half = rnum == 12

        bal_start = _snap_at(ticks, start_tick, "balance")
        bal_freeze = _snap_at(ticks, freeze_tick, "balance")
        equip_freeze = _snap_at(ticks, freeze_tick, "current_equip_value")
        rs_equip_start = _snap_at(ticks, start_tick, "round_start_equip_value")
        team_freeze = _snap_at(ticks, freeze_tick, "team_num")

        if target_steamid not in bal_start.index or target_steamid not in team_freeze.index:
            continue  # target not present this round (disconnected/spectating)

        my_team = team_freeze[target_steamid]
        target_side = "T" if my_team == 2.0 else "CT"

        money_start = bal_start.get(target_steamid)
        money_after = bal_freeze.get(target_steamid)
        equip_val = equip_freeze.get(target_steamid)
        rs_equip = rs_equip_start.get(target_steamid)

        if _is_nan(equip_val):
            equip_val = _robust_value(ticks, target_steamid, freeze_tick, "current_equip_value", start_tick, round_end_tick)
        if _is_nan(rs_equip):
            rs_equip = _robust_value(ticks, target_steamid, start_tick, "round_start_equip_value", start_tick, round_end_tick)

        if _is_nan(money_start) or _is_nan(money_after) or _is_nan(equip_val) or _is_nan(rs_equip):
            continue  # unrecoverable even with per-player fallback -- real data gap, skip this round

        money_start = int(money_start)
        money_after = int(money_after)
        cash_spent = max(0, money_start - money_after)
        equip_val = int(equip_val)
        rs_equip = int(rs_equip)

        buy_type = classify_buy_type(is_pistol, money_start, rs_equip, cash_spent, equip_val)
        no_purchase = no_purchase_activity(cash_spent, money_start, rs_equip)

        enemy_vals = equip_freeze[team_freeze != my_team].tolist()
        rifle_count = count_enemies_rifle_tier(enemy_vals)

        round_kills = kills[kills["round_num"] == rnum]
        kills_this_round = [
            {"tick": int(row["tick"]), "attacker_steamid": row["attacker_steamid"],
             "victim_steamid": row["victim_steamid"], "attacker_side": row["attacker_side"]}
            for _, row in round_kills.iterrows()
        ]

        death_row = round_kills[round_kills["victim_steamid"] == target_steamid]
        if death_row.empty:
            survived = True
            killed_by = None
            death_tick = None
            ticks_alive = None
            death_location = None
            entry_death = False
            traded = False
        else:
            survived = False
            death_tick = int(death_row.iloc[0]["tick"])
            killed_by = death_row.iloc[0]["attacker_name"]
            death_location = death_row.iloc[0]["victim_place"]
            ticks_alive = death_tick - start_tick
            victim_side_str = death_row.iloc[0]["victim_side"]

            teammate_death_events = []
            for other_sid in bal_start.index:
                if other_sid == target_steamid or other_sid not in team_freeze.index:
                    continue
                if team_freeze[other_sid] != my_team:
                    continue
                other_death = round_kills[round_kills["victim_steamid"] == other_sid]
                if not other_death.empty:
                    teammate_death_events.append((
                        int(other_death.iloc[0]["tick"]),
                        other_death.iloc[0]["attacker_steamid"],
                    ))
            teammate_ticks = [t for t, _ in teammate_death_events]

            entry_death = is_entry_death(death_tick, teammate_ticks)
            killer_sid = death_row.iloc[0]["attacker_steamid"]
            traded = was_traded(death_tick, killer_sid, victim_side_str, kills_this_round, tickrate)

        traded_a_teammate = False
        if survived:
            teammate_death_events = []
            for other_sid in bal_start.index:
                if other_sid == target_steamid or other_sid not in team_freeze.index:
                    continue
                if team_freeze[other_sid] != my_team:
                    continue
                other_death = round_kills[round_kills["victim_steamid"] == other_sid]
                if not other_death.empty:
                    teammate_death_events.append((
                        int(other_death.iloc[0]["tick"]),
                        other_death.iloc[0]["attacker_steamid"],
                    ))
        traded_a_teammate = _traded_a_teammate(target_steamid, round_kills, teammate_death_events, tickrate)

        won_round = (r["winner"] == target_side.lower())
        kills_count = int((round_kills["attacker_steamid"] == target_steamid).sum())
        assists_count = int((round_kills["assister_steamid"] == target_steamid).sum())

        facts_list.append(RoundFacts(
            round_number=rnum,
            target_side=target_side,
            won_round=bool(won_round),
            is_pistol_round=is_pistol,
            is_last_round_of_half=is_last_half,
            money_start=money_start,
            round_start_equip_value=rs_equip,
            equip_value=equip_val,
            cash_spent=cash_spent,
            buy_type=buy_type,
            no_purchase_activity=no_purchase,
            enemies_rifle_count=rifle_count,
            round_start_tick=start_tick,
            survived=survived,
            killed_by=killed_by,
            death_tick=death_tick,
            is_entry_death=entry_death,
            ticks_alive_in_round=ticks_alive,
            death_location=death_location,
            was_traded=traded,
            traded_a_teammate=traded_a_teammate,
            first_contact_location=death_location,  # NOTE: no separate "first contact" event tracked this session --
                                                      # this is an alias for death_location, not the first bullet exchanged.
            utility_thrown=count_utility_thrown(grenades, target_steamid, rnum),
            kills=kills_count,
            assists=assists_count,
            adr_this_round=0.0,    # NOT IMPLEMENTED: requires demo.damages, never explored this session
        ))

    return facts_list


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "dem files/match730_003829475414007349363_0098728153_161.dem"
    target = int(sys.argv[2]) if len(sys.argv) > 2 else 76561199492924584  # BATMAN, demo 1
    facts = build_round_facts(path, target)
    print(f"{len(facts)} RoundFacts objects built for steamid {target}")
    for f in facts[:5]:
        print(f)
