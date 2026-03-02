# For AI Researchers

v0 is a compression layer between LLMs and theorem provers. This page describes what exists, what the evidence says, and what's next.

## Setup

v0 requires Python 3.9+ and Lean 4. The fastest way to run it:

**Docker (recommended):**

```bash
git clone <repository-url>
cd v0

# Build and start the devcontainer (includes Lean 4.27.0, Mathlib cache, Python deps)
# You can also use ./scripts/devcontainer-start.sh instead of docker compose
docker compose up -d

# Compile a proof
docker exec v0c-dev python -m v0c compile tests/corpus/snippets/verify_identity.v0 --strict

# Run tests
docker exec v0c-dev make test-fast    # Python-only (seconds)
docker exec v0c-dev make test          # Full suite including Lean (minutes)
```

**Local install** (if you already have Lean 4 and elan):

```bash
cd v0
pip install -e ".[dev]"

# Set up the Lean workspace
cd lean && lake update && lake exe cache get && lake build && cd ..

# Compile and verify
python -m v0c compile tests/corpus/snippets/verify_identity.v0 -o /tmp/out.lean --strict --workspace lean/
```

**Key CLI flags for agent integration:**

| Flag | Effect |
|------|--------|
| `--verify` | Run Lean verification after emission (allows `sorry`) |
| `--strict` | `--verify` plus fail on any `sorry` (unfinished step) |
| `--gap-report` | Produce structured gap report for unfinished steps |
| `--json-errors` | Machine-readable error output |
| `--domain PATH` | Domain manifest YAML file (e.g., `analysis101.domain.yaml`) |
| `--timeout SECS` | Lean verification timeout (default: 60) |
| `--workspace PATH` | Path to Lean workspace (default: `lean/`) |

See the [Learning Guide](learning-guide.md#if-you-are-an-agent) for the full agent integration workflow.

## The argument

LLMs are trained on text. They understand textbook mathematics — "assume epsilon > 0, choose N such that..." — because that's what papers and textbooks look like. They are worse at Lean 4's type-theoretic syntax: namespace paths (`Filter.Tendsto`), unicode (`⟨`, `𝓝`, `∀`), implicit arguments, tactic DSLs.

v0 compiles textbook-style proofs to Lean 4. The LLM writes in a syntax it already knows. Lean verifies. The LLM never sees the Lean.

The compression comes from two sources:

1. **Syntax** — v0 uses English keywords (`assume`, `show`, `calc`) and indentation instead of Lean's tactic DSL, unicode operators, and brace-delimited blocks.

2. **Domain libraries** — a `world` declaration selects a curated vocabulary that maps textbook names to selected lemmas in Mathlib's large namespace. An LLM writing `tends_to(u, a)` does not need to know that this compiles to `Filter.Tendsto u Filter.atTop (nhds a)`. The domain library handles the translation.

## What exists

**Compiler:** v0 parses an indentation-based language, emits Lean 4, runs Lean, maps errors back to v0 proof steps. 15 proof constructs (plus the `lean { }` escape and aliases). Draft mode tracks unfinished steps as gaps with structured JSON reports (goal type, local context, source location).

**Domain library:** Analysis101 — undergraduate real analysis from Abbott's *Understanding Analysis*. 76 entries mapping textbook vocabulary to Mathlib. Bridge lemmas convert between filter-based Mathlib definitions and epsilon-delta textbook definitions.

**Theorems verified:** 21 proofs of 19 canonical theorems pass strict Lean verification, from completeness (Nested Interval Property) through the Mean Value Theorem. 11 are multi-step arguments (epsilon-N, case analysis, auxiliary constructions); 10 are single-step library applications. 7 of 21 use `lean { }` escape hatches for inequality steps (`linarith`, `norm_num`, `abs_lt`). T12 (Continuity Preserves Limits) is the only epsilon-delta convergence proof with zero escapes.

**Test suite:** 1499 tests. Parser, emitter, error mapper, gap reporter, domain resolution, determinism, round-trip stability.

## Side-by-side

A v0 proof of limit uniqueness:

```
world abbott.analysis as RA

theorem unique_limit(u: Nat -> Real, a: Real, b: Real)
    -> RA.tends_to(u, a) => RA.tends_to(u, b) => a = b:
    assume ha: RA.tends_to(u, a)
    assume hb: RA.tends_to(u, b)
    show a = b:
        apply RA.limit_unique
        exact ha
        exact hb
```

The same result stated directly in Lean 4 + Mathlib:

```lean
theorem limit_unique {u : ℕ → ℝ} {a b : ℝ}
    (ha : Filter.Tendsto u Filter.atTop (nhds a))
    (hb : Filter.Tendsto u Filter.atTop (nhds b)) :
    a = b :=
  tendsto_nhds_unique ha hb
```

Both are short for this theorem. The difference shows up in multi-step proofs. Here is T12 (Continuity Preserves Limits) — an epsilon-delta argument chained with epsilon-N convergence:

::::{tab-set}

:::{tab-item} v0 (verified, zero lean escapes)
```
world abbott.analysis as RA

theorem continuity_preserves_limits(f: Real -> Real,
    x: Nat -> Real, a: Real)
    -> RA.continuous_at(f, a) => RA.tends_to(x, a)
    => RA.tends_to(fun n => f(x(n)), f(a)):
    assume hf: RA.continuous_at(f, a)
    assume hx: RA.tends_to(x, a)
    show RA.tends_to(fun n => f(x(n)), f(a)):
        assume eps : Real
        assume eps_pos : eps > 0
        have h_cont := hf(eps, eps_pos)
        obtain delta, hdelta_pos, hdelta from h_cont
        have h_conv := hx(delta, hdelta_pos)
        obtain N, hN from h_conv
        use N
        assume n : Nat
        assume hn : n >= N
        exact hdelta(x(n), hN(n, hn))
```
:::

:::{tab-item} Lean 4
```lean
theorem continuity_preserves_limits (f : ℝ → ℝ) (x : ℕ → ℝ) (a : ℝ)
    (hf : ContinuousAt f a)
    (hx : Filter.Tendsto x Filter.atTop (nhds a)) :
    Filter.Tendsto (f ∘ x) Filter.atTop (nhds (f a)) := by
  exact hf.tendsto.comp hx
```
:::

::::

The v0 proof follows the English argument: continuity gives delta, convergence gives N, combine. The Lean proof is one line — `hf.tendsto.comp hx` — that delegates to Mathlib's filter composition. Both are correct, but an LLM reading the v0 version can trace each step of the mathematical reasoning. An LLM reading the Lean version must know what `ContinuousAt`, `Filter.Tendsto`, `nhds`, and `.comp` mean in Lean's type theory. See [Value Evidence](value-evidence.md) for all 21 proofs.

## Integration loop

An LLM using v0 works in a compile-fix loop. The structured gap reports make each iteration more informative than raw Lean errors:

```
                    ┌──────────────────────────────┐
                    │           LLM                │
                    │  (writes v0 proof attempt)    │
                    └──────────┬───────────────────┘
                               │ v0 source
                               ▼
                    ┌──────────────────────────────┐
                    │        v0 compiler            │
                    │  parse → AST → emit Lean 4    │
                    └──────────┬───────────────────┘
                               │ Lean 4 source
                               ▼
                    ┌──────────────────────────────┐
                    │       Lean 4 verifier         │
                    │  (lake env lean, typecheck)    │
                    └──────────┬───────────────────┘
                               │
                    ┌──────────┴───────────────────┐
                    │                              │
                    ▼                              ▼
         ┌─────────────────┐            ┌─────────────────┐
         │    Success      │            │   Gap report     │
         │  (proof valid)  │            │  • goal type     │
         └─────────────────┘            │  • local context │
                                        │  • solvability   │
                                        │  • v0 source span│
                                        └────────┬────────┘
                                                 │ JSON
                                                 │ feedback
                                                 ▼
                                        ┌─────────────────┐
                                        │  LLM revises    │
                                        │  (next attempt)  │
                                        └─────────────────┘
```

The key difference from raw Lean interaction: the gap report tells the LLM *what* remains unproved (the goal type), *what's available* (the local context), and *how hard* the remaining step is (solvability: local syntax fix, semantic fix, or strategy change). Raw Lean errors give a type mismatch message and a goal state in filter-theoretic notation that the LLM may not parse correctly.

### Gap report example

Here is a partial proof of the Algebraic Limit Theorem (sum) with two gaps marked by `hole`:

```
world abbott.analysis as RA

theorem alt_sum(u: Nat -> Real, v: Nat -> Real,
    a: Real, b: Real)
    -> RA.tends_to(u, a) => RA.tends_to(v, b)
    => RA.tends_to(fun n => u(n) + v(n), a + b):
    assume hu: RA.tends_to(u, a)
    assume hv: RA.tends_to(v, b)
    show RA.tends_to(fun n => u(n) + v(n), a + b):
        assume eps : Real
        assume eps_pos : eps > 0
        have half_pos : eps / 2 > 0:
            hole half_pos_gap
        have h_u := hu(eps / 2, half_pos)
        have h_v := hv(eps / 2, half_pos)
        obtain N1, hN1 from h_u
        obtain N2, hN2 from h_v
        use max(N1, N2)
        assume n : Nat
        assume hn : n >= max(N1, N2)
        hole final_bound
```

Running `python -m v0c gap-report alt_sum.v0 --workspace lean/` would produce output like this (illustrative — step IDs and source spans depend on the exact compilation):

```json
{
  "file": "alt_sum.v0",
  "sorry_count": 2,
  "gap_count": 2,
  "gaps": [
    {
      "gap_id": "gap_alt_sum.3",
      "step_id": "alt_sum.3",
      "goal": "eps / 2 > 0",
      "context": [
        "eps : ℝ",
        "eps_pos : eps > 0"
      ],
      "source_span": {"line": 13, "col": 12, "end_line": 13, "end_col": 17},
      "solvability": "local_semantic",
      "tactic": "linarith"
    },
    {
      "gap_id": "gap_alt_sum.9",
      "step_id": "alt_sum.9",
      "goal": "|u ↑n + v ↑n - (a + b)| < eps",
      "context": [
        "u v : ℕ → ℝ", "a b eps : ℝ",
        "eps_pos : eps > 0", "half_pos : eps / 2 > 0",
        "N1 : ℕ", "hN1 : ∀ n ≥ N1, |u ↑n - a| < eps / 2",
        "N2 : ℕ", "hN2 : ∀ n ≥ N2, |v ↑n - b| < eps / 2",
        "n : ℕ", "hn : n ≥ max N1 N2"
      ],
      "source_span": {"line": 21, "col": 8, "end_line": 21, "end_col": 13},
      "solvability": "strategy"
    }
  ]
}
```

Gap 1 is classified `local_semantic` with tactic hint `linarith` — the LLM can fill it with `by linarith` or `lean { linarith }`. Gap 2 is classified `strategy` — the LLM needs the triangle inequality argument (`|u(n) - a| + |v(n) - b|` bounds `|u(n) + v(n) - (a + b)|`), then `linarith` with the two epsilon/2 bounds. The gap report gives the LLM the exact goal and all available hypotheses, so it doesn't need to reconstruct the proof state.

### Prompt template

A minimal prompt for an LLM writing v0 proofs in a feedback loop:

**System prompt:**

```
You write formal proofs in v0, a textbook-syntax language that compiles to Lean 4.

Syntax:
- `assume h : P` — introduce a hypothesis (like "let h be a proof of P")
- `have h : P: ...` — prove an intermediate fact in an indented block
- `show P: ...` — state and prove a goal explicitly
- `obtain w, hw from h` — extract a witness from an existential
- `use expr` — provide a witness for an existential goal
- `exact term` — close a goal with a specific term
- `apply f` — reduce the goal by applying a function/lemma
- `cases h: ...` — case split on a hypothesis (branches use Lean constructor names)
- `calc expr = expr2 by ...` — equational/inequality chain
- `lean { tactic }` — escape to raw Lean when v0 constructs aren't enough
Blocks use `:` + indentation.

Domain: `world RA` activates Analysis101 (real analysis). Use `RA.` prefix
for domain names: RA.tends_to(u, a), RA.continuous_at(f, a),
RA.has_deriv_at(f, f', a), RA.is_compact(S), RA.monotone(u),
RA.is_cauchy(u).

When a gap report is provided, read the `goal` and `context` fields to
understand what remains unproved, then revise only the `hole` steps.
```

**User prompt (iteration 1):**

```
Prove: if u(n) → a and v(n) → b, then u(n) + v(n) → a + b.
Write a v0 proof using epsilon-N arguments.
```

**User prompt (iteration 2, after gap report):**

```
The compiler returned this gap report:
[paste gap report JSON]

Fix the two gaps. Gap 1 needs arithmetic. Gap 2 needs the
triangle inequality to split |u(n)+v(n)-(a+b)| into two terms.
```

The LLM sees textbook-level goals (`eps / 2 > 0`, `|u ↑n + v ↑n - (a + b)| < eps`) instead of filter-theoretic type mismatches. For agent integration, see the [Learning Guide](learning-guide.md#if-you-are-an-agent) for CLI flags and machine-readable output formats.

## Evidence

Three kinds of evidence, in decreasing order of rigor.

### Character counts (quantitative, all 21 proofs)

v0 source is 82% the size of compiled Lean across all 21 proofs (17,867 vs 21,778 characters). For multi-step proofs, v0 averages 85% of Lean; for one-liners, 75%. One proof (T18b, Mean Value Theorem) exceeds Lean at 104% because the lean escape contains a full auxiliary-function construction. Full data in [Value Evidence](value-evidence.md).

---

### Fresh-model comparison (qualitative, N=2)

:::{note}
This section describes a qualitative observation from two examples, not a benchmark. It is separate from the character counts above. The character counts are a complete census of all 21 proofs; the fresh-model comparison is a pilot observation about *structural* differences.
:::

Two theorems (T12 Continuity Preserves Limits, T11 Squeeze Theorem) were given to a fresh Claude instance with no prior exposure to the v0 codebase. The model received the theorem statement, a language reference snippet, and domain library names — then wrote proofs in both v0 and Lean 4 independently.

*T12 (Continuity Preserves Limits):* The v0 proof maps one-to-one to the English argument — "continuity gives delta" becomes `obtain delta, delta_pos, hf_local from hf(eps, eps_pos)`, "convergence gives N" becomes `obtain N, hN from hx(delta, delta_pos)`. The Lean proof requires two extra `rw` steps (`Metric.continuousAt_iff`, `Metric.tendsto_atTop`) to convert filter definitions to metric definitions before any mathematical reasoning can begin. The model noted: "The unfolding of continuous_at and tends_to into their epsilon-delta/epsilon-N forms happens implicitly [in v0]."

*T11 (Squeeze Theorem):* Both proofs follow the same epsilon-N structure. The model independently wrote a v0 proof that uses `lean { }` for the final `abs_lt` + `linarith` step — matching the existing proof's structure. The model noted that the Lean proof requires `rw [Metric.tendsto_atTop]` and `rw [Real.dist_eq]` — definitional plumbing that never appears in the English argument and that v0's domain wrappers absorb.

Both comparisons identified the same structural advantage: v0's domain library handles the filter-to-metric bridge automatically, eliminating bookkeeping steps invisible in textbook mathematics.

### LLM proof-writing benchmark (not yet run)

**No systematic benchmark exists yet.** The character counts (all 21 proofs) and fresh-model comparisons (N=2) above are the current evidence. A controlled benchmark (many theorems, multiple models, success rate and iteration count) has not been run. See [Open questions](#open-questions) below for the planned design.

## Open questions

**LLM proof-writing benchmark.** Test whether LLMs can write correct v0 proofs from theorem statements alone, using gap reports for iterative feedback. Compare success rate, iteration count, and token cost against the same LLMs writing raw Lean 4 + Mathlib. Hypothesis: structured gap reports (goal type, local context, solvability) reduce iteration count vs raw Lean errors.

## Related work

v0 is not the first tool at the intersection of LLMs and theorem provers. Key differences from related projects:

- [**LeanDojo**](https://leandojo.org/) extracts training data from Lean repos and provides a gym-style environment for tactic prediction. v0 takes the opposite approach: instead of training LLMs on Lean syntax, it compiles a simpler syntax to Lean.
- [**Lean Copilot**](https://github.com/lean-dojo/LeanCopilot) uses LLMs to suggest tactics inside Lean. v0 replaces the user-facing syntax entirely — the LLM never sees Lean.
- [**LEGO-Prover**](https://arxiv.org/abs/2310.00656) and **DSP** decompose theorem proving into sub-goals for LLMs. v0's gap reports serve a similar function but at the language level, not the proof-search level.
- [**AlphaProof**](https://deepmind.google/discover/blog/ai-solves-imo-problems-at-silver-medal-level/) (DeepMind) uses reinforcement learning for competition mathematics. v0 targets a different niche: making textbook-level formalization accessible, not solving open problems.
- [**ProofNet**](https://arxiv.org/abs/2302.12433) provides a benchmark for autoformalization. v0 could serve as a target format for autoformalization — textbook statements translate more naturally to v0 than to raw Lean.

## Adding new domains

v0 is designed to be domain-agnostic. The compiler accepts any domain library, though only one (Analysis101) has been built so far. New domains are added by writing:

1. A YAML manifest mapping textbook names to Lean/Mathlib constants
2. Bridge lemmas (in Lean) connecting textbook definitions to Mathlib's abstract formulations
3. A `world` name for the v0 `world` declaration

The compiler, parser, and emitter are unchanged. See [Library Reference](library-reference.md) for the manifest format and Analysis101 as a worked example.

### Potential domains

None of the following libraries exist yet. They illustrate how the domain library architecture could extend to other areas of mathematics, wherever Mathlib has the underlying formalization:

**Linear algebra** (`world linalg`). Map textbook names like `rank`, `nullity`, `eigenvalue` to Mathlib's `Module.rank`, `LinearMap.ker`, `Module.End.eigenvalue`. Bridge lemmas would connect finite-dimensional matrix definitions to Mathlib's abstract module theory. Target textbook: Axler's *Linear Algebra Done Right* or Strang's *Introduction to Linear Algebra*.

**Point-set topology** (`world topology`). Map `open_set`, `compact`, `connected`, `hausdorff` to Mathlib's `IsOpen`, `IsCompact`, `IsConnected`, `T2Space`. The vocabulary overlap with Analysis101 (compactness, continuity) means some bridge lemmas could be shared. Target textbook: Munkres's *Topology*.

**Elementary number theory** (`world number_theory`). Map `divides`, `prime`, `gcd`, `congruent_mod` to Mathlib's `Dvd`, `Nat.Prime`, `Nat.gcd`, `Int.ModEq`. Many results are already one-liners in Mathlib. Target textbook: Niven, Zuckerman & Montgomery's *An Introduction to the Theory of Numbers*.

Each domain requires 30–100 manifest entries and a corresponding set of Lean bridge lemmas. The compiler and parser require no changes.

## Contact

This project is maintained by the author. For collaboration inquiries, see the repository.
