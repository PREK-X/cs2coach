# Spec 02 — Guardrails (what's actually in scope for a solo hackathon build)

> Most of the notes' enterprise security material (7-pillar arch, SPIFFE, Agent Gateways,
> Red/Blue/Green teaming) is NOT your problem at this scale. (Notes §10.2, §10.10)
> This file lists ONLY the guardrails that genuinely apply to you and are cheap to do.

## 1. Sandboxing (Notes §10.3, §11.9 — highest value / lowest effort item)
- Demos are untrusted binary files downloaded off HLTV/FACEIT/the game. Treat them as
  hostile input.
- Run the parsing step with your coding agent's terminal sandboxing ON.
- Before big multi-file agent edits, `git commit` a checkpoint so you can roll back.

## 2. Supply chain / slopsquatting (Notes §10.3)
- Versions are pinned in AGENTS.md and requirements. Before letting an agent `pip install`
  anything it suggested in the same turn, confirm the package actually exists on PyPI with
  real history. awpy, demoparser2, polars, anthropic are verified real. Anything else the
  agent proposes = check first.

## 3. Least-privilege API key (Notes §10.5)
- `ANTHROPIC_API_KEY` in an env var, never in code, never in a committed file, never pasted
  into a prompt. Add `.env` to `.gitignore` on commit 1.

## 4. The LLM has no dangerous powers by design (Notes §9.5 authority tiers)
- Layer 3 is DRAFT tier: it emits text only. It cannot write files, call game APIs, place
  trades, or send anything. There is nothing here that moves money or state, so no
  Policy Server / AP2 / human-in-the-loop-for-spending machinery is needed. Keep it that way.
  The moment you add "auto-post my review to Reddit" or similar, revisit this. (Notes §11.9)

## 5. Output validation (Notes §10.4)
- Never render raw model text as if it's trusted. Parse the JSON, validate keys and length,
  reject on failure. A vibe-coded "just print whatever the model said" is the frontend-does-
  too-much anti-pattern in miniature.

## 6. Cost / runaway guard (Notes §5, §10.6)
- One LLM call per round + one synthesis call per match. A 24-round match = ~25 calls, not
  25,000. If a retry loop starts hammering the API, stop it — that's your self-inflicted
  "denial of wallet." Log token spend per run.

## What is deliberately NOT here (so you don't build it, Notes §10.10, §7)
- No Policy Server (structural + semantic gates) — nothing irreversible to gate.
- No context-resolver placeholder system — no real PII flows through this.
- No multi-agent security, no observability pipeline beyond "read the tool calls / log spend."
