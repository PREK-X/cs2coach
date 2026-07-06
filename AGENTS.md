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

## Add a new rule here every time the agent screws up the same way twice. (Notes §2)
- (empty — fill as you go)
