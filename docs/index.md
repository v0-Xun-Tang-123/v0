# v0

Write formal proofs in textbook syntax. Lean 4 checks everything.

Here is Continuity Preserves Limits — in English, in v0, and in Lean 4. The v0 proof follows the English argument step-by-step: continuity gives delta, convergence gives N, combine.

::::{tab-set}

:::{tab-item} English
If $f$ is continuous at $a$ and $x_n \to a$, then $f(x_n) \to f(a)$.

Given $\varepsilon > 0$, continuity gives $\delta$ with $|x - a| < \delta \Rightarrow |f(x) - f(a)| < \varepsilon$. Convergence gives $N$ with $|x_n - a| < \delta$ for $n \geq N$. Then $|f(x_n) - f(a)| < \varepsilon$ for $n \geq N$.
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA  -- opens the Real Analysis domain library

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

The v0 proof reads top-to-bottom: assume, obtain, use, show. The Lean proof is one opaque line — `hf.tendsto.comp hx` — that requires knowing what `ContinuousAt`, `Filter.Tendsto`, and `nhds` mean. v0 compiles to Lean 4 (a line-by-line tactic-mode translation — see [About](about.md#what-the-compiler-produces)); Lean verifies it. [21 verified proofs of 19 theorems](value-evidence.md) (11 multi-step arguments, 10 library applications), 0 axioms added.

## I'm a mathematician

- [About v0](about.md) — what v0 does and why
- [Tutorial](tutorial.md) — install, write your first proof, see Lean verify it
- [Value Evidence](value-evidence.md) — 21 proofs (11 multi-step, 10 library applications) in English, Lean, and v0
- [Language Reference](language-reference.md) — syntax and semantics of every construct

## I'm an AI researcher

- [About v0](about.md) — the compression argument
- [For AI Researchers](for-ai-researchers.md) — evidence, integration loop, open questions
- [Value Evidence](value-evidence.md) — 21 proofs (11 multi-step, 10 library applications) in English, Lean, and v0
- [Library Reference](library-reference.md) — domain libraries and how to add new ones

## I'm building with v0

- [Learning Guide](learning-guide.md) — structured reading order, proof patterns, quick reference
- [Architecture](internals.md) — compiler pipeline, gap reports, source maps
- [Error Catalog](errors.md) — every error category with examples and fixes
- [Limitations](limitations.md) — what v0 cannot express

```{toctree}
:maxdepth: 2
:hidden:

about
whats-next
value-evidence
tutorial
language-reference
for-ai-researchers
learning-guide
library-reference
internals
errors
limitations
changelog
```
