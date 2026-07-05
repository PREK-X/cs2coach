# Spec 03 — Build Plan (risk-first, hackathon-sized)

> Ordered so the thing most likely to kill the project dies FIRST. Do NOT build the
> pretty parts before proving the scary part. This ordering is the direct antidote to
> your documented "start strong, scatter" pattern (Notes §10.8 session convergence).

## Phase 0 — Prove-or-die (target: first 2 hours, DO NOT SKIP)
- [ ] venv, pinned installs (`awpy==2.0.2`, `demoparser2==0.41.3`).
- [ ] Record ONE of your own CS2 matchmaking demos, or grab one FACEIT demo.
- [ ] Run `Demo(path).parse()` and print `.rounds`, `.kills`, `.ticks`.
- [ ] **GO/NO-GO GATE:** does your own POV demo parse without error?
      - YES -> continue, pitch stays "review your own matches."
      - NO  -> switch to FACEIT demos, narrow pitch to "FACEIT review." Decide NOW.
- Everything else is worthless if this gate fails, so spend the tokens here first (Notes §4).

## Phase 1 — Feature engine (Layer 1)  [deterministic, zero API cost to test]
- [ ] Write `evals/` cases first (already drafted). (Notes §2, §9.5 EDD)
- [ ] Implement `RoundFacts` builder for the target player from the dataframes.
- [ ] Buy-type classifier, survived/traded logic, death_location via nav mesh.
- [ ] `pytest` green on Layer 1 scenarios before touching Layer 2.

## Phase 2 — Mistake detector (Layer 2)  [deterministic RULES, zero API cost]
- [ ] Implement each rule as a pure function `f(facts) -> MistakeFlag | None`.
- [ ] Every rule needs its 2 positive + 1 negative eval case passing. (Notes §9.5)
- [ ] Logic lives in code, NOT in prompt instructions. (Notes §11.9 shift-left)

## Phase 3 — LLM coach (Layer 3)  [now, and only now, spend real API budget]
- [ ] Per-round explainer on the CHEAP model. Strict-JSON output, validated. (Notes §5)
- [ ] Hallucination-guard eval via LLM-as-judge (the no-utility case). (Notes §9.5)
- [ ] End-of-match synthesis: ONE frontier-model call ranking recurring mistakes. (Notes §5)

## Phase 4 — Output
- [ ] CLI: `python coach.py demo.dem --player <steamid>` -> pretty JSON + readable summary.
- [ ] THAT is your demoable MVP. Stop here if time is tight.

## Phase 5 — STRETCH ONLY (fence this off, do not start until 1-4 are done)
- [ ] Minimal web view of the round-by-round coaching. Judge the RENDERED page, not the
      code — check it on mobile. (Notes §10.8 "judge the artifact")
- [ ] If you build a backend: no secrets in client code, default-deny on any data. (Notes §10.4)

## Convergence rule (tape this to your monitor, Notes §10.8)
Every time you feel the urge to jump to a "cooler" feature before Phase 4 works
end-to-end, that IS the pattern. The demo is Phase 0-4 converging. A half-built fancy
UI on top of a parser that only works on one demo is a lost session, not progress.

## Review discipline per phase (Notes §11.7 Tier 2, §10.5 Vibe Diff)
- Before merging any agent-generated diff: read it. Real packages? Error handling beyond
  the happy path? Do you understand it well enough to debug it at judging time?
- Before running anything that hits the API in a loop: paraphrase in one sentence what it
  will do and roughly how many calls it makes. (Your manual "Vibe Diff.")
- Mine your "no, not like that" corrections. If the agent keeps making the same wrong
  assumption, that's a new AGENTS.md line, not a thing to re-explain every session. (Notes §10.8)
