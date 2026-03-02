# Value Evidence

21 verified proofs of 19 theorems from Abbott's *Understanding Analysis*, from completeness through the Mean Value Theorem. Each is shown three ways: plain English, Lean 4 + Mathlib, and v0.

All 21 v0 proofs pass strict Lean verification.

## What counts as value evidence

A v0 proof is value evidence when it reads essentially the same as an English proof of the original statement, compiles against Lean, and is shorter than the equivalent Lean proof. If the English proof and the v0 proof are not obviously equivalent, that signals either a readability problem in v0, or that the proof skipped necessary steps and over-relied on Mathlib.

## Soundness

v0 adds no axioms and performs no proof search. Every v0 proof compiles to Lean 4 source and is verified by Lean's kernel. Running `#print axioms` on any compiled theorem shows only Lean's core axioms (`propext`, `Quot.sound`) and `Classical.choice` — the axiom of choice used throughout Mathlib for real analysis.

Verification uses `--strict` mode: any `sorry` (an unfinished proof step) causes compilation to fail. All 21 proofs pass strict verification with zero `sorry`.

Domain names compile to Mathlib constants: `RA.tends_to(u, a)` emits `Filter.Tendsto u Filter.atTop (nhds a)`, `RA.continuous_at(f, a)` emits `ContinuousAt f a`. Bridge lemmas like `tends_to_iff_tendsto` convert between Mathlib's filter-based definitions and the epsilon-delta forms used in textbook proofs. The bridge lemmas themselves are proved in Lean against Mathlib — they add no axioms.

## What the proofs show

**Structure.** 21 proofs cover 19 theorems (T4 (Monotone Convergence Theorem) is covered by T9b, T14 (Preservation of Compact Sets) by T18a). 11 of 21 proofs are multi-step arguments: epsilon-N convergence proofs (T8, T9a, T9b, T10, T11, T12; T9b uses `lean { }` escapes), case analyses (T18a, T19), auxiliary-function constructions (T18b), and mixed arguments (T7c, T7b). The remaining 10 are single-step library applications — 5 of these (T2, T3, T7a, T16, T17) are genuinely one-step facts, and 5 (T1, T5, T6, T13, T15) invoke deep results (completeness, compactness) where the mathematical content lives in the bridge layer. For these 5 "one-step" deep-result proofs, the bridge lemma being called contains the actual proof work — the v0 source calls it in one step, but the bridge layer may contain dozens of lines.

**Proof techniques demonstrated.** The multi-step proofs use `assume`, `have`, `obtain`, `show`, `use`, `suffices`, `cases`, and `lean { }` escapes. T12 (Continuity Preserves Limits) contains no `lean { }` escape blocks — it chains epsilon-delta continuity with epsilon-N convergence using v0 constructs and domain library calls. The domain library's bridge lemmas (`tends_to_iff_tendsto`, `continuous_at_iff_ContinuousAt`) pre-convert Mathlib's filter definitions to the epsilon-delta/epsilon-N forms that textbook proofs use, so the v0 source never references `Filter.Tendsto` or `nhds` directly. T8 (ALT Product) shows the bounded-sequence argument. T18b (MVT) constructs an auxiliary function and applies Rolle's theorem.

**Readability.** v0 proofs read top-to-bottom: assume the hypotheses, show the conclusion, provide the proof. Lean proofs require familiarity with `Filter.Tendsto`, `nhds`, `⟨⟩`, and Mathlib's naming conventions. A fresh LLM given two theorem statements (T11, T12) and the v0 language reference — but no existing proofs — independently wrote v0 proofs that tracked the English argument step-by-step, and noted that the equivalent Lean proofs required definitional plumbing (`rw [Metric.tendsto_atTop]`, `rw [Real.dist_eq]`) absent from the mathematical argument. Details in [For AI Researchers](for-ai-researchers.md).

**Size.** For multi-step proofs — epsilon-N arguments, case analyses, auxiliary constructions — v0 averages 85% of the compiled Lean size. This is the weighted total: sum of v0 chars / sum of Lean chars across the 11 multi-step proofs, not the mean of per-proof ratios. Individual multi-step ratios range from 62% (T7b) to 104% (T18b) — see breakdown below. For one-step library applications, 75%. Overall across all 21 theorems: 82% (17,867 vs 21,778 characters). Character counts compare v0 source against the compiled Lean that `v0c compile` emits — not against the idiomatic Mathlib one-liners shown in the chapter-page tabs. Character count is a size proxy, not a readability measure — shorter code is not necessarily more readable. v0 *statements* are shorter — `tends_to(u, a)` vs `Filter.Tendsto u Filter.atTop (nhds a)`.

**Escape hatch rate.** 7 of 21 proofs (33%) use `lean { }` escape blocks. All 7 escape for arithmetic or order-theoretic reasoning — `linarith`, `norm_num`, `abs_lt`, or `not_lt.mp` — where Lean's decision procedures or order lemmas replace manual steps. The remaining 14 proofs are pure v0. This rate is a tracked metric: as the domain library grows (e.g. adding native arithmetic-tautology discharge), the goal is to reduce it. T8 (ALT Product, 2618 chars) has the highest escape content — the bounded-sequence argument requires extended `lean { }` blocks for algebraic manipulation. T9b and T18b also have substantial escapes. T12 (Continuity Preserves Limits) is the only multi-step epsilon-delta proof with zero escapes.

**Vocabulary.** v0 uses 15 proof constructs (plus the `lean { }` escape and aliases like `either`, `enough`) and 76 domain names. Lean uses its full tactic language, Mathlib's large namespace, and unicode. An LLM trained on English text has likely encountered `assume` and `show` in mathematical writing. It is unlikely to have encountered `Filter.Tendsto ... Filter.atTop (nhds ...)` outside Lean-specific training data.

## Summary

:::{note}
The v0 proofs are human-written and verified by Lean (`--strict` mode, zero `sorry`). Character counts compare the v0 source file against the Lean tactic-mode file that `v0c compile` emits — the same file Lean verifies. The Lean code in the chapter-page tabs is idiomatic Mathlib (shortest known proof, often a one-liner library call) — not an equivalent-effort structured proof. The English proof sketches are LLM-generated approximate comparisons. Neither the English nor the Lean tabs are verified. Refer to Abbott's textbook for the correct proofs.
:::

| # | Theorem | Abbott | v0 chars | Lean chars | Ratio | Type |
|---|---------|--------|----------|------------|-------|------|
| T1 | Nested Interval Property | 1.4.1 | 659 | 838 | 79% | one-step |
| T2 | Archimedean Property | 1.4.2 | 269 | 392 | 69% | one-step |
| T3 | Density of Q in R | 1.4.3 | 357 | 516 | 69% | one-step |
| T5 | Bolzano-Weierstrass | 2.5.5 | 622 | 808 | 77% | one-step |
| T6 | Cauchy Criterion | 2.6.4 | 358 | 523 | 68% | one-step |
| T7a | Limit of 1/n → 0 | 2.2.4 | 276 | 397 | 70% | one-step |
| T7b | Uniqueness of Limits | 2.2.7 | 408 | 658 | 62% | multi-step |
| T7c | Eventually Positive | Ex. 2.3.3 | 665 | 875 | 76% | multi-step |
| T8 | ALT — Product | 2.3.3 | 2618 | 2992 | 88% | multi-step |
| T9a | ALT — Sum | 2.3.3 | 1184 | 1388 | 85% | multi-step |
| T9b | Monotone Convergence | 2.4.2 | 1064 | 1297 | 82% | multi-step |
| T10 | Order Limit Theorem | 2.3.4 | 1071 | 1340 | 80% | multi-step |
| T11 | Squeeze Theorem | 2.3.3 | 1306 | 1448 | 90% | multi-step |
| T12 | Continuity Preserves Limits | 4.3.2 | 947 | 1399 | 68% | multi-step |
| T13 | Extreme Value Theorem | 4.4.2 | 547 | 755 | 72% | one-step |
| T15 | Heine-Cantor | 4.4.8 | 434 | 589 | 74% | one-step |
| T16 | Differentiable ⟹ Continuous | 5.2.3 | 443 | 584 | 76% | one-step |
| T17 | Chain Rule | 5.2.5 | 613 | 725 | 85% | one-step |
| T18a | Intermediate Value Theorem | 4.5.1 | 905 | 1050 | 86% | multi-step |
| T18b | Mean Value Theorem | 5.3.3 | 2060 | 1990 | 104% | multi-step |
| T19 | Darboux's Theorem | 5.2.7 | 1061 | 1214 | 87% | multi-step |
| | **Total** | | **17,867** | **21,778** | **82%** | |

T4 (Monotone Convergence Theorem) is covered by T9b. T14 (Preservation of Compact Sets) is covered by T18a — hence 21 proofs for 19 theorems.

T18b (Mean Value Theorem) is the only proof where v0 exceeds Lean in size (104%). This is the capstone theorem: the lean escape contains the full Rolle's theorem argument including auxiliary function construction and continuity/differentiability proofs. T18b signals where v0's current expressiveness boundary lies — the auxiliary-function pattern exceeds what the domain library can absorb without dedicated support.

## Proofs by chapter

```{toctree}
:maxdepth: 2

value-evidence-ch1
value-evidence-ch2
value-evidence-ch4
value-evidence-ch5
```

Use the tabs on each chapter page to compare formats side by side.

## What next

- [Tutorial](tutorial.md) — write your own proofs with worked examples
- [Language Reference](language-reference.md) — syntax and semantics of every construct
- [Library Reference](library-reference.md) — the Analysis101 API and how to add new domains
- [For AI Researchers](for-ai-researchers.md) — the compression argument and open questions

