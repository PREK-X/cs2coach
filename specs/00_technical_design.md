# Spec 00 — Technical Design (source of truth)

> This is the ASSET. The code is a disposable build artifact. If this spec is solid,
> the whole codebase can be regenerated. (Notes §11.1)

## 1. The one-line intent
Take a CS2 demo file + one player's Steam ID, and return round-by-round tactical
coaching that explains *why* rounds were lost (economy, positioning, trades), not just
*what* the stats were.

## 2. The critical honesty note (read before building anything)
The AI is the THIN layer. The THICK layer is deterministic:
`parse demo -> compute features -> detect mistakes (rules) -> LLM explains`.
~70% of your build time and risk is in parsing + feature engineering, NOT the agent.
The "80% problem" (Notes §4) lands specifically on: POV matchmaking demos parse with
higher error rates than pro demos. Test YOUR OWN demo on day 1, hour 1. If it doesn't
parse, the project is dead and you need to know that before you build anything on top.

## 3. Architecture (layers, strict one-direction data flow)

```
+---------------------------------------------------------------+
|  Layer 0: INGEST (deterministic code, sandboxed)              |
|  awpy Demo(...).parse() -> Polars dataframes                  |
|  rounds / kills / damages / bomb / grenades / ticks + nav     |
+------------------------------+--------------------------------+
                               v
+---------------------------------------------------------------+
|  Layer 1: FEATURE ENGINE (deterministic code, TESTABLE)      |
|  Per round, for the target player, compute a RoundFacts obj:  |
|  economy state, buy type, survived?, traded?, first contact   |
|  location, killed-while-exposed?, utility used, etc.          |
|  THIS is where correctness is won or lost. Heavily tested.    |
+------------------------------+--------------------------------+
                               v
+---------------------------------------------------------------+
|  Layer 2: MISTAKE DETECTOR (deterministic RULES, not LLM)    |
|  Pure functions: force_buy_when_should_save(facts) -> bool    |
|  Each returns a typed MistakeFlag. Cheap, explainable, tested.|
|  (Notes §11.9 "shift intelligence left" — logic in code,      |
|   not in prompt instructions)                                 |
+------------------------------+--------------------------------+
                               v
+---------------------------------------------------------------+
|  Layer 3: LLM COACH (the actual agent, DRAFT-ONLY)           |
|  Input: RoundFacts + fired MistakeFlags (compact, one round). |
|  Output: 1-3 sentences of human coaching per round + a match  |
|  summary. Never sees raw dataframes. (Notes §5, §9.5)         |
+------------------------------+--------------------------------+
                               v
+---------------------------------------------------------------+
|  Layer 4: OUTPUT / UI                                         |
|  CLI JSON first. Optional simple web view LATER, not for MVP. |
+---------------------------------------------------------------+
```

## 4. Why layered this way (the "why," so the agent makes good edge-case calls, Notes §11.2)
- Determinism where it must be provable: money math and "did you die exposed" are facts,
  not opinions. If the LLM invents those, the whole product loses trust. So facts are code.
- The LLM is only trusted with the one thing it's good at: turning a structured situation
  into readable, prioritised advice. That's the correct division of labour.
- Layering means you can test layers 1-2 with zero API cost, and swap the model in layer 3
  without touching anything else. (Notes §9.6 — skills/layers are the unit of improvement)

## 5. Data contract: RoundFacts (the "shape" every layer agrees on, Notes §11.2)
This is the single most important object. Define it once, freeze it.

```python
# schema, pseudocode — pin the real types in code
RoundFacts = {
    "round_number": int,
    "target_side": "CT" | "T",
    "won_round": bool,
    "is_pistol_round": bool,            # True for rounds 1 and 13 (MR12); classifier returns "pistol" and exits
    "is_last_round_of_half": bool,      # True for rounds 12 and 24 (MR12); suppresses force-buy flag
    "money_start": int,                 # parse_ticks(["balance"]) at round_start tick — maps to m_iAccount, confirmed working
    "round_start_equip_value": int,     # parse_ticks(["round_start_equip_value"]) — gear carried in from previous round, confirmed working
    "equip_value": int,                 # parse_ticks(["current_equip_value"]) at freeze_end — gear after buying, confirmed working
    "cash_spent": int,                  # player_spawn event: user_cash_spent_this_round — confirmed working
    "buy_type": "pistol" | "full" | "force" | "eco" | "save" | "half" | "unclassified",  # see §5a
    "enemies_equip_value_est": int,     # avg current_equip_value of opposing side at freeze_end
    "round_start_tick": int,            # rounds df "start" column — tick the round began
    "survived": bool,
    "killed_by": str | None,
    "death_tick": int | None,           # kills df "tick" for the event where target is victim; None if survived
    "ticks_alive_in_round": int | None, # Layer 1 derived: death_tick - round_start_tick; None if survived
    "death_location": str | None,       # kills df victim_place
    "was_traded": bool,                 # did a teammate kill the player who killed the target within N ticks?
    "traded_a_teammate": bool,
    "first_contact_location": str | None,
    "utility_thrown": int,
    "kills": int,
    "assists": int,
    "adr_this_round": float,
}
```

## 5a. buy_type classifier design (thresholds + reasoning)

Inputs (all in RoundFacts): `is_pistol_round`, `money_start`, `round_start_equip_value`,
`cash_spent`, `equip_value`.

Key principle: `equip_value` alone is insufficient. `cash_spent` alone is insufficient.
equip_value=$2500 is a force buy if the player had $2500 total; it is a deliberate
half-buy if they had $6000. The classifier uses both to distinguish commitment from outcome.
`round_start_equip_value` is required for save/eco because cash_spent=0 can mean
"deliberately saving" (player has default pistol) OR "already had full gear" (survived
with a rifle from last round). These require different treatment.

### CS2 fixed prices that anchor the thresholds (ground truth, not guesses)
- AK-47: $2700 | M4A4: $3100 | M4A1-S: $2900
- Full armor (helmet): $650 | Light armor (no helmet): $350 | Defuse kit: $400
- Smoke: $300 | Flash: $200 | HE: $300 | Molotov/Inc: $400
- Minimum T full buy (AK + armor + smoke): ~$3700
- Minimum CT full buy (M4 + armor + kit + smoke): ~$4300
- Practical full buy with 2-3 utility (either side): ~$4000-4750

### Classification logic — ordered, first match wins

```
CHECK 1: is_pistol_round → "pistol"  [EXIT — no further checks]
  Rounds 1 and 13 (MR12). All players start at $800; standard thresholds
  do not apply. Pistol rounds excluded from all buy-type classification.
  Derivation: round_number == 1 or round_number == 13
  Overtime (rounds 25, 31, ...) deferred; out of MVP scope.

CHECK 2: equip_value >= 4000 → "full"
  Catches both "bought full kit this round" AND "carried full gear from last round
  (survived, cash_spent ~= 0)". Outcome is the classification; intent does not matter.
  Threshold: $4000 is conservative (bare AK+armor = $3350; $4000 guarantees 1+ utility).
  $3700 is a defensible alternative.
  OVERLAP RESOLVED: equip_value >= 4000 AND cash_spent < 500 → "full", not "save".
  Player held their full buy from last round. "save" and "eco" are unreachable here.

CHECK 3: (cash_spent + round_start_equip_value) < 500 → "save"
  Combined resource commitment, not cash_spent alone.
  cash_spent=0 + round_start_equip=$200 (default kit) → total $200 → "save" ✓
  cash_spent=0 + round_start_equip=$1200 (carried MP9) → total $1200 → NOT save ✓
  Threshold: Five-SeveN/Tec-9 = $500; Deagle = $700. Below $500 total = default
  pistol only. Follows directly from item prices. Solid.

CHECK 4: (cash_spent + round_start_equip_value) < 1500 → "eco"
  Light total resource commitment. No SMG, no rifle.
  Cheapest SMG (MP9): $1250; Mac-10: $1050. Below $1500 = nothing rifle-tier.
  Follows directly from SMG prices. Solid.
  cash_spent=$800 (Deagle), round_start_equip=$200 → total $1000 → "eco" ✓
  cash_spent=$0, round_start_equip=$1200 (carried MP9) → total $1200 → "eco" ✓

CHECK 5 (force — explicit conditions, NOT a catch-all):
  money_start < 4500             (insufficient funds for a full buy)
  AND cash_spent >= 1500         (made a real buy, not a light spend)
  AND cash_spent >= money_start * 0.60  (committed >= 60% of available funds)
  AND equip_value < 4000         (still not a full-buy outcome)
  → "force"
  Meaning: walked in with insufficient funds, committed most of them, still underequipped.
  HONEST: the 60% threshold is a judgment call, arbitrary in the 50-70% range.
  Needs real data to tune. Named a known gap, not a settled number.
  money_start=$2000, cash_spent=$1600 (80%), equip=$2700 → "force" ✓
  money_start=$3000, cash_spent=$1500 (50%), equip=$2000 → "unclassified" (only 50%)

CHECK 6: money_start >= 4500 → "half"
  Had enough for a full buy; chose not to. Deliberate situational downgrade.
  Known simplification: side-unaware. CT minimum is ~$4300; $4500 adds a small buffer.
  T-side minimum is $3700, so a T-player with $4000 who buys $2500 equip would fall
  through to "unclassified" — acceptable for MVP. Side-aware split is a noted future gap.

CHECK 7: → "unclassified"
  Does NOT mean force. Means the round does not fit cleanly into defined buckets.
  Example: money_start=$3000, cash_spent=$1500 (50%), equip=$2000.
  Not eco (total commitment >= $1500), not force (only 50% of funds), not half
  (money_start < $4500). These cases exist; label them honestly.

### Confidence table
| Threshold                   | Confidence | Basis                                       |
|-----------------------------|------------|---------------------------------------------|
| save: total < $500          | High       | Pistol item prices are fixed constants      |
| eco: total < $1500          | High       | SMG prices are fixed constants              |
| full: equip_value >= $4000  | Medium     | $3700-4000 both defensible; chose high end  |
| half: money_start >= $4500  | Medium     | Side-unaware judgment call; noted as gap    |
| force: 60% of funds         | Low        | Arbitrary in 50-70% range; needs real data  |

## 6. Data contract: MistakeFlag
```python
MistakeFlag = {
    "code": "FORCE_BUY_LOW_ODDS" | "DIED_UNTRADED_ENTRY" | "SAVED_UNNECESSARILY"
            | "NO_UTILITY_ON_EXECUTE" | "OVEREXTENDED_POST_PLANT" | ... ,
    "round_number": int,
    "severity": "info" | "warn" | "high",
    "evidence": str,   # plain-English fact string, e.g. "$1400 vs full-buy enemy"
}
```
The `evidence` string is what the LLM reads. The LLM never recomputes it. (Notes §11.9
context hygiene — the model consumes resolved facts, never raw state it could hallucinate off.)

## 7. LLM interface contract (Layer 3)
- Input per round: the RoundFacts dict + list of MistakeFlags for that round ONLY.
- Two model tiers (Notes §5 routing):
  - Per-round explainer: cheap/fast model.
  - End-of-match synthesis ("your 3 biggest recurring problems"): frontier model, ONE call.
- Output format: strict JSON, no prose preamble, parse-and-validate. If it won't parse,
  reject and retry once, then fail loudly. (Notes §10.4 — never trust raw model text as UI.)
- The LLM is DRAFT tier: text for a human, no side effects. (Notes §9.5)

## 8. Explicit non-goals for MVP (kill scope creep — Notes §7, §9.11, §10.8)
Your documented pattern is starting strong then scattering. These are OUT for the hackathon:
- No live/real-time coaching. Post-match only.
- No multi-agent A2A architecture. One agent + deterministic layers. (Notes §6.2, §9.2)
- No fancy web dashboard for MVP. CLI + JSON. UI is a stretch goal, clearly fenced.
- No fine-tuning, no custom model. (Notes §9.6)
- No support for pro-demo team-level strategy. ONE player, YOUR demos, matchmaking/FACEIT.
- No AP2/UCP/payments, no A2UI. (Notes §6.3, §6.4)

## 9. The demo that decides go/no-go
Before writing Layer 1, prove Layer 0 on a REAL POV demo you recorded yourself. If awpy
throws on your own matchmaking POV demo, either (a) find the demoparser2 flag that helps,
or (b) fall back to FACEIT demos (server-side, parse cleaner) and narrow the pitch to
"FACEIT match review." Decide this in hour 1, not hour 20. (Notes §4, §11.5 Forensic mode:
get the actual error/evidence before guessing at a fix.)
