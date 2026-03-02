# Chapter 4 — Functional Limits and Continuity

Four theorems from Abbott Chapter 4: continuity, compactness, and the intermediate value theorem.

*The v0 tabs are verified source (`--strict` mode, zero sorry). The English and Lean 4 tabs are approximate comparisons — not verified against Lean.*

## T12: Continuity Preserves Limits (Abbott 4.3.2)

If $f$ is continuous at $a$ and $x_n \to a$, then $f(x_n) \to f(a)$.

::::{tab-set}

:::{tab-item} English
Given $\varepsilon > 0$, continuity gives $\delta$ with $|x - a| < \delta \Rightarrow |f(x) - f(a)| < \varepsilon$. Convergence gives $N$ with $|x_n - a| < \delta$ for $n \geq N$.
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

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T12_ContinuityPreservesLimits

theorem T12_continuity_preserves_limits(f: Real -> Real,
    x: Nat -> Real, a: Real)
    -> RA.continuous_at(f, a)
    => RA.tends_to(x, a)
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

*T12 is the only epsilon-delta convergence proof among the 21 that uses zero `lean { }` escape hatches — it chains epsilon-delta continuity with epsilon-N convergence entirely in v0. (T7b, T18a, and T19 are also multi-step with zero escapes, but their proof bodies are structured library calls rather than epsilon-delta arguments.)*
:::

::::

## T13: Extreme Value Theorem (Abbott 4.4.2)

A continuous function on a compact set attains its maximum.

::::{tab-set}

:::{tab-item} English
The image $f(K)$ is compact (continuous image of compact is compact). A compact subset of $\mathbb{R}$ is bounded and closed, so it contains its supremum. That supremum is $f(x)$ for some $x \in K$.
:::

:::{tab-item} Lean 4
```lean
theorem extreme_value_max (f : ℝ → ℝ) (K : Set ℝ)
    (hK : IsCompact K) (hne : K.Nonempty)
    (hf : ContinuousOn f K) :
    ∃ x ∈ K, ∀ y ∈ K, f y ≤ f x := by
  exact hK.exists_isMaxOn hne hf.continuousOn
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T13_ExtremeValue

theorem T13_extreme_value_max(f: Real -> Real, K: Set[Real])
    -> RA.is_compact(K) => K.Nonempty
    => RA.continuous_on(f, K)
    => exists x: Real, K(x)
       and forall y: Real, K(y) => f(y) <= f(x):
    assume hK: RA.is_compact(K)
    assume hne: K.Nonempty
    assume hf: RA.continuous_on(f, K)
    show exists x: Real, K(x)
        and forall y: Real, K(y) => f(y) <= f(x):
        exact RA.extreme_value_max(hK, hne, hf)
```
:::

::::

## T15: Heine-Cantor Theorem (Abbott 4.4.8)

Continuous on compact implies uniformly continuous.

::::{tab-set}

:::{tab-item} English
Suppose not. Then there exist $x_n, y_n$ with $|x_n - y_n| \to 0$ but $|f(x_n) - f(y_n)| \geq \varepsilon$. Compactness gives convergent subsequences $x_{n_k} \to c$ and $y_{n_k} \to c$. Continuity at $c$ contradicts $|f(x_{n_k}) - f(y_{n_k})| \geq \varepsilon$.
:::

:::{tab-item} Lean 4
```lean
theorem heine_cantor (f : ℝ → ℝ) (K : Set ℝ)
    (hK : IsCompact K) (hf : ContinuousOn f K) :
    UniformContinuousOn f K := by
  exact hK.uniformContinuousOn_of_continuous hf
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T15_HeineCantor

theorem T15_heine_cantor(f: Real -> Real, K: Set[Real])
    -> RA.is_compact(K) => RA.continuous_on(f, K)
    => RA.uniform_continuous_on(f, K):
    assume hK: RA.is_compact(K)
    assume hf: RA.continuous_on(f, K)
    show RA.uniform_continuous_on(f, K):
        exact RA.heine_cantor(hK, hf)
```
:::

::::

## T18a: Intermediate Value Theorem (Abbott 4.5.1)

If $f$ is continuous on $[a,b]$ and $v$ is between $f(a)$ and $f(b)$, then $f(c) = v$ for some $c \in [a,b]$.

::::{tab-set}

:::{tab-item} English
Bisect $[a,b]$: at least one half has $f$ values on both sides of $v$. Repeat. The nested intervals converge to $c$; continuity gives $f(c) = v$.
:::

:::{tab-item} Lean 4
```lean
theorem ivt (f : ℝ → ℝ) (a b v : ℝ) (hab : a ≤ b)
    (hf : ContinuousOn f (Set.Icc a b))
    (hv : (f a ≤ v ∧ v ≤ f b) ∨ (f b ≤ v ∧ v ≤ f a)) :
    ∃ c ∈ Set.Icc a b, f c = v := by
  rcases hv with ⟨hav, hvb⟩ | ⟨hbv, hva⟩
  · exact intermediate_value_Icc hab hf hav hvb
  · exact intermediate_value_Icc' hab hf hbv hva
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T18_IVT

theorem T18_ivt(f: Real -> Real, a: Real, b: Real, v: Real)
    -> a <= b
    => RA.continuous_on(f, Set.Icc(a, b))
    => (f(a) <= v and v <= f(b))
       or (f(b) <= v and v <= f(a))
    => exists c: Real, Set.Icc(a, b)(c) and f(c) = v:
    assume hab: a <= b
    assume hf: RA.continuous_on(f, Set.Icc(a, b))
    assume hv: (f(a) <= v and v <= f(b))
        or (f(b) <= v and v <= f(a))
    show exists c: Real, Set.Icc(a, b)(c) and f(c) = v:
        cases hv:
            case inl(h):
                cases h as (hav, hvb):
                    exact RA.intermediate_value_theorem(
                        hab, hf, hav, hvb)
            case inr(h):
                cases h as (hbv, hva):
                    exact RA.intermediate_value_theorem_symm(
                        hab, hf, hva, hbv)
```
:::

::::
