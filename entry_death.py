def is_entry_death(death_tick, teammates_death_ticks: list) -> bool:
    if death_tick is None:
        return False
    if not teammates_death_ticks:
        return True
    return death_tick <= min(teammates_death_ticks)  # <= (not <): a genuine tie at the minimum flags all tied players, not an arbitrary single pick
