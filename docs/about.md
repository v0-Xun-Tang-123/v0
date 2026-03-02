# About v0

## The problem

Formal verification works. Lean 4 and [Mathlib](https://leanprover-community.github.io/mathlib4_docs/) can check real analysis, measure theory, algebraic geometry — most of undergraduate and much of graduate mathematics. But the proofs look like this:

```lean
theorem tendsto_sub_nhds_zero_iff {f : α → G} {a : G} {l : Filter α} :
    Tendsto (fun x => f x - a) l (𝓝 0) ↔ Tendsto f l (𝓝 a) :=
  ⟨fun h => by simpa using h.add tendsto_const_nhds,
   fun h => by simpa using h.sub tendsto_const_nhds⟩
```

This is fine for the type checker. It is not fine for an LLM trying to read, write, or reason about the proof. The namespace paths (`Filter.Tendsto`, `𝓝`), implicit arguments, tactic DSLs, and unicode operators are a foreign language — far from the textbook prose that LLMs train on.

## What v0 does

v0 compiles textbook-style proofs to Lean 4. Lean checks correctness. You never touch Lean directly.

The same kind of result in v0:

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

English keywords. Indentation for structure. Lemma names that read like textbook vocabulary. This encoding is closer to the math textbooks that LLMs train on — compare the Lean example above and judge for yourself.

## Why shorter text matters for LLMs

LLMs have fixed context windows. Every token spent on syntax (`⟨`, `by simpa using`, `tendsto_const_nhds`) is a token not spent on mathematical reasoning.

v0 proof *statements* use fewer tokens — `RA.tends_to(u, a)` vs `Filter.Tendsto u Filter.atTop (nhds a)`. Proof *bodies* may use more lines because they spell out `assume` and `show` explicitly, but the vocabulary is familiar. An LLM working with v0:
- **Fewer syntax errors** — `assume`, `show`, `calc` are English words; the compiler translates them to valid Lean. A syntax error in v0 is caught before Lean runs.
- **Follows the argument linearly** — textbook structure from hypotheses to conclusion, fewer implicit arguments to track

Lean still verifies everything. v0 is a more natural encoding for the channel between an LLM and a theorem prover. Whether this translates to measurably fewer iterations is an open question — see [For AI Researchers](for-ai-researchers.md).

## How it works

1. You write proofs in v0 using a [domain library](library-reference.md) that pins definitions and lemma names to textbook concepts
2. The [compiler](internals.md) translates to Lean 4
3. Lean verifies correctness and v0 maps errors back to your proof steps
4. In draft mode, unfinished steps are tracked as gaps with structured reports (goal type, local context, source location)

The compiler is 15 proof constructs (plus aliases like `either`, `given`, `split`, `enough`). The complexity lives in domain libraries — curated mappings from textbook vocabulary to selected lemmas in Mathlib's large namespace.

## What the compiler produces

Here is T12 (Continuity Preserves Limits) in v0, and the Lean 4 that `v0c compile` actually emits:

::::{tab-set}

:::{tab-item} v0 source
```
world abbott.analysis as RA
module MVP.T12_ContinuityPreservesLimits

theorem T12_continuity_preserves_limits(f: Real -> Real,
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

:::{tab-item} Compiled Lean 4 (actual output)
```lean
namespace MVP.T12_ContinuityPreservesLimits

theorem T12_continuity_preserves_limits (f : Real → Real)
    (x : Nat → Real) (a : Real):
    RA.continuous_at f a → RA.tends_to x a
    → RA.tends_to (fun n => f (x n)) (f a) := by
  intro (hf : RA.continuous_at f a)          -- v0:step.1
  intro (hx : RA.tends_to x a)              -- v0:step.2
  show RA.tends_to (fun n => f (x n)) (f a) -- v0:step.3
  intro (eps : Real)                         -- v0:step.3.show.1
  intro (eps_pos : eps > 0)                  -- v0:step.3.show.2
  have h_cont := hf eps eps_pos              -- v0:step.3.show.3
  obtain ⟨delta, hdelta_pos, hdelta⟩ := h_cont
  have h_conv := hx delta hdelta_pos         -- v0:step.3.show.5
  obtain ⟨N, hN⟩ := h_conv                  -- v0:step.3.show.6
  use N                                      -- v0:step.3.show.7
  intro (n : Nat)                            -- v0:step.3.show.8
  intro (hn : n >= N)                        -- v0:step.3.show.9
  exact hdelta (x n) (hN n hn)              -- v0:step.3.show.10

end MVP.T12_ContinuityPreservesLimits
```
:::

::::

Each v0 line maps to one Lean tactic. `assume` becomes `intro`, `obtain ... from` becomes `obtain ⟨...⟩ :=`, function-call syntax `hf(eps, eps_pos)` becomes juxtaposition `hf eps eps_pos`. Step markers (`-- v0:step.N`) trace each Lean line back to the v0 source for error mapping. The domain names (`RA.continuous_at`, `RA.tends_to`) are resolved by the domain library's bridge files in the Lean workspace. The Lean kernel verifies this output — v0 adds nothing.

## Design principles

**Lean is the verifier.** v0 adds no axioms and performs no proof search. A proof is accepted only if the emitted Lean typechecks. You can verify this with `#print axioms` on any compiled theorem — the only axioms are Lean's core axioms and `Classical.choice` (used by Mathlib).

**Textbook syntax.** Blocks use `:` + indentation. Keywords are English (`assume`, `suffices`, `show`, `calc`). A `world` declaration selects a domain library so users work with textbook names, not Mathlib paths.

**Single meaning per program.** Each construct has one interpretation. The compiler does not guess. When a step depends on a lemma, the lemma must be named. Contrast with Lean, where `simp` may close a goal by any combination of hundreds of rewrite rules — the proof works, but a reader (human or LLM) cannot tell *why* without running the simplifier. In v0, each step names what it uses.

**Disposable.** The compiler is designed to be replaced. Clean pipeline, stable formats, strict module boundaries — so that a better compiler could slot in without changing the domain libraries or proof files. The domain libraries are the durable value: curated mappings from textbook vocabulary to Mathlib, with bridge lemmas that took real effort to write. The surface syntax, parser, and emitter are scaffolding. If someone builds a better front-end for Lean, the domain libraries transfer. See [Limitations](limitations.md) for what the current compiler cannot express.

## What you gain, what you lose

| | v0 | Lean 4 directly |
|---|---|---|
| **Syntax** | English keywords, indentation | Tactic DSL, unicode, implicit arguments |
| **Vocabulary** | `tends_to(u, a)` | `Filter.Tendsto u Filter.atTop (nhds a)` |
| **Verification** | Lean kernel (identical guarantees) | Lean kernel |
| **Error feedback** | Structured gap reports (goal, context, solvability) | Raw type mismatches in Lean notation |
| **Tactic language** | 15 proof constructs + aliases + `lean { }` escape | Full Lean tactic DSL |
| **Verification time** | 5–120s per file (Lean subprocess) | Same (Lean kernel) |
| **Metaprogramming** | None | `MetaM`, `TacticM`, macros, elaborators |
| **Proof automation** | None (each step explicit) | `simp`, `aesop`, `omega`, custom tactics |
| **Domains available** | Analysis101 (76 entries) | All of Mathlib |
| **Community tooling** | None | LSP, Lean Copilot, LeanDojo, widgets |

v0 trades expressiveness for readability. If you need the full Lean tactic language, metaprogramming, or automation — use Lean directly. v0 is designed for the case where an LLM (or a student) writes proofs in textbook vocabulary and Lean checks them. See [Limitations](limitations.md) for details.

## Where this is going

The first demo is undergraduate real analysis — 19 theorems from Abbott's *Understanding Analysis*, completeness through the Mean Value Theorem. This is a proof of concept.

The goal is a large library of formalized mathematics in v0 format — readable, verified, and designed for AI agents to work with. Each domain gets a curated library that maps textbook vocabulary to Mathlib. New domains are added by writing new domain manifests and bridge lemmas; the compiler is the same.

Readability is not fixed by taste. The goal is to improve it empirically — by testing what AI agents can actually read, write, and correct. The surface syntax will evolve based on evidence from real use.

## Current status

The compiler and Analysis101 domain library are stable; the API may change.

21 proofs of 19 canonical theorems pass strict Lean verification — 11 multi-step arguments and 10 single-step library applications. 76 domain concepts mapped to Mathlib. 7 of 21 proofs use `lean { }` escape hatches — all for inequality steps (`linarith`, `norm_num`, `abs_lt`) that v0 does not yet have native constructs for. T12 (Continuity Preserves Limits) is the only epsilon-delta convergence proof with zero escapes. 1499 tests.

See the [Tutorial](tutorial.md) for working examples you can compile now.

## Contributing

v0 is maintained by the author. The most useful contributions are new domain libraries — they extend v0's reach without changing the compiler.

**Adding a domain library:** Write a YAML manifest mapping textbook names to Lean/Mathlib constants, bridge lemmas connecting textbook definitions to Mathlib's abstract formulations, and a test suite verifying the bridges. See [Library Reference](library-reference.md) for the manifest format and Analysis101 as a worked example.

**Reporting issues:** File issues on the GitHub repository. Include the v0 source that fails, the error message, and the expected behavior.

**What not to contribute (yet):** Compiler changes, new keywords, or syntax modifications. The surface syntax is deliberately small and stable. Changes to the compiler require design discussion first.
