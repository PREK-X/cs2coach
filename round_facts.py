from dataclasses import dataclass
from typing import Literal, Optional

BuyType = Literal["pistol", "full", "eco", "save", "underbuy"]
Side = Literal["CT", "T"]


@dataclass
class RoundFacts:
    round_number: int
    target_side: Side
    won_round: bool
    is_pistol_round: bool
    is_last_round_of_half: bool
    money_start: int
    round_start_equip_value: int
    equip_value: int
    cash_spent: int
    buy_type: BuyType
    no_purchase_activity: bool
    enemies_rifle_count: int
    round_start_tick: int
    survived: bool
    killed_by: Optional[str]
    death_tick: Optional[int]
    is_entry_death: bool
    ticks_alive_in_round: Optional[int]
    death_location: Optional[str]
    was_traded: bool
    traded_a_teammate: bool
    first_contact_location: Optional[str]
    utility_thrown: int
    kills: int
    assists: int
    adr_this_round: float
