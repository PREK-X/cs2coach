# Spec 04 — Notes Coverage Map

> You asked me to apply EVERYTHING in the notes, including the things you're missing.
> Applying everything the RIGHT way includes deliberately NOT applying the enterprise
> parts — using them all would be the exact scope-inflation the notes warn against
> (Notes §7, §10.10). Here is every section, and where it landed.

| Notes § | Concept | Applied to this project? | Where |
|---|---|---|---|
| §1 | Agent = Model + Harness | Yes | Whole design: the harness (Layers 0-2 + validation) is the real work; model is Layer 3. |
| §2 | AGENTS.md + tests-first | Yes | `AGENTS.md`, `evals/` written before code. |
| §3 | Conductor vs Orchestrator | Yes (habit) | Build plan: use Conductor for Layer 0 parsing (unfamiliar), Orchestrator for boilerplate. |
| §4 | The 80% problem | Yes — central | Phase 0 gate: the last 20% (POV demo parse reliability) is surfaced first. |
| §5 | Economics / model routing | Yes | Cheap model per round, frontier model once for synthesis. Facts-only context. |
| §6.1 | MCP "don't build what you can consume" | Yes | Using awpy/demoparser2 instead of writing a parser. MCP server itself: not needed for MVP. |
| §6.2 | A2A multi-agent | Deliberately NO | Spec 00 §8 non-goals. One agent + deterministic layers. Multi-agent = needless complexity here. |
| §6.3 | A2UI | Deliberately NO | No dynamic agent-generated UI in MVP. |
| §6.4 | AP2/UCP payments | Deliberately NO | Nothing spends money. |
| §9 | Agent Skills | Yes (exactly one) | `.agent/skills/round-loss-analysis/`. One skill, real multi-step judgment. Not 50 skills (Notes §9.11). |
| §9.5 | Skill evals, authority tiers | Yes | Eval cases + LLM as DRAFT tier only. |
| §9.8 | DAG composition | Partial/conceptual | The layer flow IS a small DAG (structured objects passed, not raw LLM text). No heavy orchestrator. |
| §10.2 | 7-pillar security arch | Deliberately NO (mostly) | Spec 02. Only the solo-relevant slivers kept. |
| §10.3 | Sandboxing + slopsquatting | Yes | Spec 02 §1-2. Demos are untrusted binary input. |
| §10.4 | Vibe-coded app vulns | Yes (for stretch UI) | Spec 02 §5, Phase 5 note. |
| §10.5 | Least privilege / Vibe Diff | Yes | Scoped env-var key; Vibe Diff in review discipline. |
| §10.6 | Observability (lite) | Yes | Log tool calls + token spend; watch for retry loops. |
| §10.8 | Evaluation / session convergence | Yes — central | Phase-ordering + convergence rule directly target your abandonment pattern. |
| §11.1 | Spec is the asset | Yes | This whole `specs/` folder exists because of this. |
| §11.2 | What a real spec contains | Yes | Spec 00: design + versions + why + scenarios. |
| §11.3 | Markdown vs YAML | Yes | Narrative in Markdown, skill frontmatter + eval config in YAML/JSON. |
| §11.4 | Instruction hierarchy | Yes | Chat = orchestration, `specs/` = design, `.agent/skills/` = procedure, AGENTS.md = rules. |
| §11.5 | Five execution modes | Yes (habit) | Forensic mode for the Phase 0 gate; Architect mode (pin versions) for scaffolding. |
| §11.6 | MCP server example | Optional stretch | Could expose parsed results over MCP later as résumé practice. Not MVP. |
| §11.7 | Code review tiers | Yes | Tier 2 review discipline in Phase notes; skip Tier 3. |
| §11.9 | Zero-trust guardrails | Scaled to fit | Sandboxing yes; Policy Server / context resolver NOT needed (no irreversible actions). |

## The blunt summary
You are NOT missing "more architecture." Looking at your history, the thing you're most
likely missing is FINISHING. This whole spec is arranged so the boring, provable core
(parse -> facts -> rules) is done and demoable before any tempting shiny layer. If you
ship Phase 0-4 and nothing else, you have a real, novel, working agent project. If you
start Phase 5 before Phase 4 works, you have another abandoned repo.
