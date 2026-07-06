# AGENTS.md — CS2 Round Coach

> Always-loaded project rules. Keep this SHORT. This is the "README for the agent,"
> not a design doc. Design lives in `specs/`. Procedures live in `.agent/skills/`.
> (Notes §2, §9.3, §11.4)

## What this project is
An agent that reads a CS2 demo (`.dem`), extracts structured round/economy/position
data with plain code, and produces per-round tactical coaching for ONE target player.
The LLM only reasons over already-extracted facts. It never parses the demo itself.

## Tech stack (PINNED — do not let the agent default to stale versions, Notes §11.2/§11.5)
- Python == 3.12  (awpy requires >=3.11; 3.12 has prebuilt demoparser2 wheels)
- awpy == 2.0.2
- demoparser2 == 0.41.3
- polars (comes with awpy; convert to pandas only when a lib needs it)
- anthropic (LLM client) — model string set in specs/, not hardcoded in logic
- pytest for tests/evals
- Use a venv: `python -m venv .venv && source .venv/bin/activate`

## Hard rules
- NEVER put the demo-parsing logic inside an LLM prompt. Parsing is deterministic code.
- NEVER hardcode the API key. Read from env var `ANTHROPIC_API_KEY`. (Notes §6.1, §10.5)
- The LLM layer is DRAFT-ONLY. It writes coaching text for a human to read. It does not
  mutate files, hit game APIs, or spend money. (Notes §9.5 authority tiers)
- Route cheap work (formatting, summarising one round) to a cheap/fast model; save the
  frontier model for the full-match synthesis pass. (Notes §5 model routing)
- Every LLM call gets ONLY the structured facts for the round(s) in question — never the
  whole parsed dataframe dumped into context. (Notes §5, §9.5 token budget)

## Workflow
- Design intent lives in `specs/`. Read the relevant spec file BEFORE writing code.
- Write the eval case (`evals/`) BEFORE the feature. (Notes §2 step 2, §9.5 EDD)
- Run `pytest` before every commit. Conditional-LGTM: don't merge red. (Notes §11.7)
- Parsing runs in a sandbox / low-privilege shell — demos are untrusted binary input
  downloaded off the internet. Sandboxing on. (Notes §10.3, §11.9)

## Known limitations (document here, fix later)
- OT not supported: is_pistol_round and is_last_round_of_half assume MR12 (rounds 1/12/13/24). A match that goes to overtime will misclassify OT pistol rounds and last-round-of-half suppression. All current demo files end before round 24 — not triggered yet.
- buy_type thresholds validated against a single 21-round demo only — not confirmed to generalise to other matches or skill levels.
- Full-buy gate ($4800) is side-unaware: CT minimum is $4800 (M4A4 + vest+helmet + kit + smoke), T minimum is $4000 (AK + vest+helmet + smoke). T players with $4000-$4799 are classified as underbuy rather than eco/save, which is correct but imprecise.
- "underbuy" merges what was previously "force" and "half" — does not distinguish between deliberate strategic underbuy (had money, chose less) and economic force buy (had limited funds, committed most). No grounded criterion exists yet to split them.
- no_purchase_activity requires round_start_equip_value < 1000 to avoid flagging carried-gear rounds (player survived with full buy, spent $0 buying because they didn't need to). Only fires when player had full-buy money, started with little gear, and bought nothing.
- Verified baseline for this demo is 197 player-rounds, not 210 (21 rounds x 10 players). 13 rows are dropped due to NaN economy fields: 12 rows are dls.amirkm rounds 10-21 (player's current_equip_value and round_start_equip_value go permanently NaN starting round 10, while balance freezes at a flat $800 from round 13 onward — consistent with the player disconnecting/going inactive; these rounds are excluded entirely from Layer 1/2 rather than fabricating values). 1 row is Spectre round 7 (round_start_equip_value NaN, an isolated tick-snapshot gap, not a pattern).
- enemies_rifle_count counts enemy players with current_equip_value >= 2700 (AK-47 price) at freeze_end. Chosen over a flat average because averaging hides bimodal enemy economies (e.g. one $6000 stacked player + four $200 pistols averages to a misleadingly low number and hides the real threat).
- was_traded uses a 2-second trade window (TRADE_WINDOW_SECONDS in trade_detection.py), converted to ticks via the demo's actual tickrate (128 for this demo). This is NOT a verified CS2 constant — no authoritative source agrees on a single trade-window number. Treat it as an assumption at the same confidence tier as the side-unaware $4800 full-buy threshold.
- force_buy_low_odds (final): buy_type == "underbuy" AND money_start < side rifle floor AND NOT is_last_round_of_half. Side floor is side-aware: $1800 for T (Galil AR), $2900 for CT (M4A1-S) — the cheapest rifle on each side. enemies_rifle_count was tried and DROPPED from this rule: measured contribution was 0-3 rows out of 61-67 underbuy rows across two demos, i.e. money_start alone was already doing nearly all the discriminating work. Final validated firing rate: 19.7% of underbuy rows in demo 1 (12/61), 7.5% in demo 2 (5/67, one suppressed by is_last_round_of_half). Checked against exactly two matches — not confirmed to generalise beyond that. Same confidence tier as the buy_type thresholds above.
- BUG (fixed, not a design simplification): an earlier version of force_buy_low_odds used a flat $2900 floor for both sides, framed as "cannot afford any rifle." This was not an approximation like the side-unaware $4800/$4000 full-buy split (which never claimed a T player literally couldn't afford anything below $4800 — only that they wouldn't reach "full" classification). The flat $2900 claim was factually false: Galil AR ($1800, T-side) is well below $2900, so 7 real rows across both demos (T-side players with money_start $2300-$2850) were incorrectly flagged as priced out of any rifle when they could have bought a Galil. Fixed with the side-aware floor above. Do not describe this fix as "same tier as the full-buy simplification" — it was a wrong claim on real data, not a documented tradeoff.
- enemies_rifle_count is currently UNUSED by any rule. It was built for force_buy_low_odds, measured at 0-3 rows of contribution out of 61-67 underbuy rows across two demos, and dropped from that rule for being close to dead weight. No other rule currently reads it. Kept in the schema for possible future use, not an oversight — if it's still unused when the next rule set gets built, reconsider whether it should be removed entirely.
- died_untraded_entry (final, implemented in mistake_detector.py) flags ONLY the target's own first-death-of-round on their team (no time cutoff — "first" is relative to teammates, not an absolute tick threshold from round start). Validated against real data: only 1 of 42 real entry deaths in demo 1 happened within 10 seconds of round start (2.4%) — a fixed early-seconds cutoff would have missed the overwhelming majority, confirming the no-cutoff definition is correct for this data. Does not model aggression, role (entry fragger vs support), or positioning intent — a support player who happens to die first still counts. Uses the existing 2-second trade window (trade_detection.py) with its existing caveat: unverified CS2 constant, same confidence tier as the side-unaware $4800 threshold.
- is_entry_death (entry_death.py) uses death_tick <= min(teammates' death ticks), not strict <. This is a deliberate choice for tied death ticks: if two teammates die on the exact same tick and both are the round's earliest death, both get flagged as entry deaths rather than an arbitrary single pick based on iteration order. Checked both demos for ties at the minimum tick specifically (not just any tie) — none found in 21+23 rounds, so this path is untested against real data; only theoretically justified.
- FIXED: the data-completeness gap above (rows dropped on an unrelated NaN) is resolved. Root cause: round_start_equip_value genuinely goes NaN for ~50-150 ticks starting at the exact tick a round begins (parser lag before the prop populates), then resolves to the correct value shortly after, still within the same round. Fix: when the global nearest-tick snapshot is NaN for a player/field, fall back to searching that specific player's own tick series for the nearest tick where the field is valid, instead of dropping the row. Confirmed against both demos: row counts went 197->198 (demo 1) and 229->230 (demo 2), exactly +1 each, zero rows now dropped for either demo. dls.amirkm's rounds 10-21 exclusion (demo 1) is untouched by this fix and remains a deliberate policy decision, not a bug.

- build_round_facts.py is the real, permanent, committed pipeline (demo path + target steamid -> list[RoundFacts]). Everything before this was throwaway scratch scripts re-run from scratch each session — not reproducible. Consolidates every validated fix this session: robust per-player NaN fallback (bounded to the current round only, see next line), buy_type, no_purchase_activity, enemies_rifle_count, is_entry_death, was_traded, traded_a_teammate. NOT implemented (explicit placeholders, not fabricated): utility_thrown (0) and adr_this_round (0.0) both require demo.grenades/demo.damages, never explored this session. first_contact_location is currently an alias for death_location — no separate "first contact" event tracking exists yet.
- BUG (found and fixed during build_round_facts.py construction, before commit): the per-player NaN fallback must be bounded to the current round's tick range. An unbounded version correctly fixed Spectre/LUFFY's small ~100-tick gaps but silently pulled a STALE value from round 9 for dls.amirkm's rounds 10-21 (permanently NaN for the rest of the match) instead of correctly treating that data as unrecoverable. Caught by testing dls.amirkm's row count before committing (got 21 rows, expected 9) — not caught by inspection alone. Fixed by bounding the fallback search to [round_start, round_end]. Verified after fix: dls.amirkm correctly returns exactly 9 rows (rounds 1-9), Spectre/LUFFY still correctly recovered.

## Add a new rule here every time the agent screws up the same way twice. (Notes §2)
- (empty — fill as you go)
