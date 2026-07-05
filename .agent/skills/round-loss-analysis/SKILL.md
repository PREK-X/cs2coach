---
name: round-loss-analysis
description: |
  Analyze a single CS2 round's structured facts to explain why the target player lost
  or underperformed. Use this when turning one round's RoundFacts + MistakeFlags into
  short tactical coaching, or when deciding which mistake rules apply to a round.
  Do NOT use this to parse demo files (that is deterministic code, not this skill), and
  do NOT use it for whole-match summary (that is the synthesis pass, a separate step).
version: 0.1.0
license: MIT
allowed-tools: Read
---

# Round Loss Analysis

## When to use
- You have a single `RoundFacts` object and its fired `MistakeFlag`s.
- You need 1-3 sentences of prioritised, specific coaching for that round.

## When NOT to use
- Parsing `.dem` files — that is Layer 0 deterministic code.
- Match-level "your recurring problems" summary — that is the synthesis pass (frontier model).
- Any situation where you'd need to recompute a number. Numbers arrive pre-computed as facts.

## Workflow
1. Read the RoundFacts and the list of MistakeFlags. Trust them as ground truth.
2. If multiple flags fired, coach the HIGHEST-severity one first. One round, one main lesson.
3. Phrase advice as a concrete next-time action, not a description of what happened.
   Bad: "You died in the open." Good: "Clear that angle with a flash before you peek."
4. Use ONLY facts present in the input. If utility_thrown == 0, do not mention a smoke.
   Inventing a fact is the single worst failure here — it destroys the tool's credibility.
5. Keep it under 40 words. Output strict JSON: {round_number, advice, priority}.

## Anti-patterns to avoid
- Do not restate stats the player can already see ("you had 0 kills"). Add insight, not a mirror.
- Do not hedge into uselessness ("maybe consider possibly playing safer").
- Do not moralise about skill. Coach the decision, not the player.

## Output format
```json
{"round_number": 12, "advice": "Force-buying $1400 into a full-buy rarely pays; save and take a full round next.", "priority": "warn"}
```
