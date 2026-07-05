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

Scenario: Force buy against a full-buy enemy on low round-win odds is flagged
  Given buy_type == "force"
  And enemies_equip_value_est indicates a full buy
  And it is not the last round of a half
  When mistake detection runs
  Then a MistakeFlag with code "FORCE_BUY_LOW_ODDS" and severity "warn" is produced
  And its evidence string names both money values

Scenario: A justified force buy is NOT flagged (negative case, Notes §9.5 red-team)
  Given buy_type == "force"
  And it IS the final round before a side switch where saving is pointless
  When mistake detection runs
  Then no "FORCE_BUY_LOW_ODDS" flag is produced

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
