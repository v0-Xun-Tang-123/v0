# Changelog

## Pre-release (current)

**2026-03-01 — Doc site rewrite**

Documentation restructured for three audiences (mathematicians, AI researchers, agents). Value evidence page with 21 proofs in English, Lean, and v0 side-by-side. Gap report examples and LLM integration loop documented. Evidence section restructured by rigor level.

**2026-03-01 — Multi-step proof rewrites**

11 of 21 proofs are multi-step arguments (corrected from 12; T10 was miscounted as two proofs): epsilon-N convergence proofs (T7b, T7c, T8, T9a, T9b, T10, T11, T12), case analyses (T18a, T19), and auxiliary-function constructions (T18b). T12 (Continuity Preserves Limits) contains no lean escapes.

**2026-02-28 — Doc site design and value evidence**

New pages: For AI Researchers, Value Evidence. Audience paths on landing page. Tutorial rewritten. Internals retitled to Architecture. Learning guide expanded with agent section. Tactic-chooser merged into learning guide.

**2026-02-18 — Phase 7 complete**

19/19 canonical theorems verified end-to-end. Domain manifest: 76 entries. Bridge audit: 76 green, 0 yellow, 0 red. 1499 tests passing.

**2026-02-18 — Phase 5–6: Domain library and first theorems**

Analysis101 domain library: 76 entries mapping textbook vocabulary to Mathlib. Bridge lemmas connecting epsilon-delta definitions to filter-based Mathlib formulations. First three theorems verified end-to-end (T7, T9, T18).

**2026-02-17 — Phase 4: Domain manifest and name resolution**

Domain manifest YAML format. Name resolution from textbook vocabulary to Lean/Mathlib constants. Bridge lemma infrastructure.

**2026-02-16 — Phase 3: Error mapping**

Error mapper: Lean JSON errors mapped back to v0 proof steps. 20/20 localization accuracy. Gap reporter: structured JSON reports for unfinished proof steps with goal type, local context, solvability classification.

**2026-02-15 — Phase 2: Lean emission**

Lean 4 emitter: v0 AST to Lean tactic-mode proofs. Source maps (v0 step ID to Lean line). Verifier integration via `lake env lean`. Strict mode: reject `sorry`. 68/68 deterministic emission.

**2026-02-15 — Phase 1: Parser and AST**

Lark grammar for v0 surface syntax. AST builder with stable node IDs and source spans. Canonical printer with round-trip stability. 62/62 files: parse, round-trip, determinism, semantic preservation.

**2026-02-14 — Project start**

Initial commit. Research queries and design exploration.
