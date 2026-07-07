# Spec 01 — BDD Scenarios (the contract with the agent)

> Given/When/Then forces State > Action > Outcome thinking and kills vague prompting.
> Write these BEFORE the code. Each maps to a pytest case in evals/. (Notes §2, §11.2)

## Layer 0 — Ingest

Scenario: Parse a valid POV demo
  Given a .dem file recorded from CS2 matchmaking
  When I run the ingest step
  Then a rounds dataframe with >= 16 rows is returned
  And no unhandled exception is raised

Scenario: Corrupt or unsupported demo fails loudly
  Given a truncated or non-CS2 .dem file
  When I run the ingest step
  Then a clear IngestError is raised naming the file
  And the pipeline stops (does NOT pass empty data downstream, Notes §11.9 fail-loud)

## Layer 1 — Feature engine

Scenario: Buy type is classified from money and equipment
  Given a round where the target player starts with $1400 and buys $1500 of equipment
  When RoundFacts is computed
  Then buy_type == "force"

Scenario: Death-while-exposed is detected from position + nav mesh
  Given the target player dies in an open map area with no nearby cover
  When RoundFacts is computed
  Then death_location is set
  And the untraded-entry mistake can be evaluated against it

## Layer 2 — Mistake detector

Scenario: Underbuy below the side's cheapest rifle price on low round-win odds is flagged
  Given buy_type == "underbuy"
  And money_start is below the side-aware rifle floor ($1800 T / $2900 CT)
  And it is not the last round of a half
  When mistake detection runs
  Then a MistakeFlag with code "FORCE_BUY_LOW_ODDS" and severity "warn" is produced
  And its evidence string names money_start and the side's rifle floor
  (Revision note: the original "force" buy_type category and the
  enemies_equip_value_est condition were both dropped during implementation —
  see AGENTS.md for why. This scenario reflects the shipped design, not the
  original draft.)

Scenario: A justified underbuy is NOT flagged (negative case, Notes §9.5 red-team)
  Given buy_type == "underbuy"
  And it IS the final round before a side switch where saving is pointless
  When mistake detection runs
  Then no "FORCE_BUY_LOW_ODDS" flag is produced

Scenario: A player who can afford their side's cheapest rifle is NOT flagged
  Given buy_type == "underbuy"
  And money_start is above the side-aware rifle floor (e.g. a T player with $2500,
  which clears the $1800 Galil floor but not a flat $2900 floor)
  When mistake detection runs
  Then no "FORCE_BUY_LOW_ODDS" flag is produced
  (Regression scenario for a real bug: an earlier flat-$2900 floor for both sides
  incorrectly flagged T players who could afford a Galil AR.)

Scenario: An untraded first death on the target's own team is flagged
  Given the target player died
  And is_entry_death is true (first death on their team this round, no time cutoff)
  And was_traded is false
  When mistake detection runs
  Then a MistakeFlag with code "DIED_UNTRADED_ENTRY" and severity "high" is produced

Scenario: An entry death that was traded is NOT flagged (negative case)
  Given the target player died as the entry death
  But was_traded is true
  When mistake detection runs
  Then no "DIED_UNTRADED_ENTRY" flag is produced

Scenario: A later, non-entry death is NOT flagged by died_untraded_entry
  Given the target player died untraded
  But is_entry_death is false (not the first death on their team this round)
  When mistake detection runs
  Then no "DIED_UNTRADED_ENTRY" flag is produced

Scenario: A full buy with zero utility thrown is flagged
  Given buy_type == "full"
  And utility_thrown == 0 (zero grenades actually released -- see AGENTS.md for
  the held-vs-thrown entity distinction this depends on)
  When mistake detection runs
  Then a MistakeFlag with code "NO_UTILITY_ON_FULL_BUY" and severity "warn" is produced

Scenario: A full buy where utility was thrown is NOT flagged (negative case)
  Given buy_type == "full"
  And utility_thrown >= 1
  When mistake detection runs
  Then no "NO_UTILITY_ON_FULL_BUY" flag is produced

Scenario: An eco/underbuy round with no utility is NOT flagged (negative case)
  Given buy_type != "full" (e.g. "underbuy" or "eco")
  And utility_thrown == 0
  When mistake detection runs
  Then no "NO_UTILITY_ON_FULL_BUY" flag is produced
  (Not having grenades on a round you didn't buy them is expected, not a mistake.)

## Layer 3 — LLM coach

Scenario: Coaching output is valid parseable JSON
  Given a RoundFacts object and one MistakeFlag
  When the per-round explainer runs
  Then the response parses as JSON with keys {round_number, advice, priority}
  And advice is <= 40 words

Scenario: The coach does not invent facts not in the input (hallucination guard)
  Given RoundFacts where utility_thrown == 0
  When the explainer runs
  Then the advice does not claim the player used a specific grenade
  (Evaluated by LLM-as-judge rubric, Notes §9.5. This is the failure mode that kills trust.)

## End-to-end

Scenario: Full match produces a summary of recurring problems
  Given a fully parsed demo for one target player
  When the whole pipeline runs
  Then a match_summary with a ranked list of the top 3 recurring mistake codes is returned
  And each item cites how many rounds it occurred in
