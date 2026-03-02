# Chapter 5 — The Derivative

Four theorems from Abbott Chapter 5: differentiation, the chain rule, and the mean value theorem.

*The v0 tabs are verified source (`--strict` mode, zero sorry). The English and Lean 4 tabs are approximate comparisons — not verified against Lean.*

## T16: Differentiable Implies Continuous (Abbott 5.2.3)

If $f'(a)$ exists, then $f$ is continuous at $a$.

::::{tab-set}

:::{tab-item} English
$f(x) - f(a) = \frac{f(x) - f(a)}{x - a} \cdot (x - a) \to f'(a) \cdot 0 = 0$ as $x \to a$.
:::

:::{tab-item} Lean 4
```lean
theorem diff_implies_cont (f : ℝ → ℝ) (f' a : ℝ)
    (hderiv : HasDerivAt f f' a) : ContinuousAt f a := by
  exact hderiv.continuousAt
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T16_DiffImpliesCont

theorem T16_diff_implies_cont(f: Real -> Real, f_prime: Real, a: Real)
    -> RA.has_deriv_at(f, f_prime, a) => RA.continuous_at(f, a):
    assume hderiv: RA.has_deriv_at(f, f_prime, a)
    show RA.continuous_at(f, a):
        exact RA.differentiable_implies_continuous(hderiv)
```
:::

::::

## T17: Chain Rule (Abbott 5.2.5)

If $g'(a)$ and $f'(g(a))$ exist, then $(f \circ g)'(a) = f'(g(a)) \cdot g'(a)$.

::::{tab-set}

:::{tab-item} English
Write the difference quotient as $\frac{f(g(x)) - f(g(a))}{g(x) - g(a)} \cdot \frac{g(x) - g(a)}{x - a}$. The first factor tends to $f'(g(a))$; the second to $g'(a)$.
:::

:::{tab-item} Lean 4
```lean
theorem chain_rule (f g : ℝ → ℝ) (f' g' a : ℝ)
    (hg : HasDerivAt g g' a) (hf : HasDerivAt f f' (g a)) :
    HasDerivAt (f ∘ g) (f' * g') a := by
  exact hf.comp a hg
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T17_ChainRule

theorem T17_chain_rule(f: Real -> Real, g: Real -> Real,
    f_prime: Real, g_prime: Real, a: Real)
    -> RA.has_deriv_at(g, g_prime, a)
    => RA.has_deriv_at(f, f_prime, g(a))
    => RA.has_deriv_at(fun x => f(g(x)), f_prime * g_prime, a):
    assume hg: RA.has_deriv_at(g, g_prime, a)
    assume hf: RA.has_deriv_at(f, f_prime, g(a))
    show RA.has_deriv_at(fun x => f(g(x)), f_prime * g_prime, a):
        exact RA.chain_rule(hg, hf)
```
:::

::::

## T18b: Mean Value Theorem (Abbott 5.3.3)

If $f$ is continuous on $[a,b]$ and differentiable on $(a,b)$, there exists $c \in (a,b)$ with $f'(c) = \frac{f(b) - f(a)}{b - a}$.

::::{tab-set}

:::{tab-item} English
Define $g(x) = f(x) - f(a) - \frac{f(b) - f(a)}{b - a}(x - a)$. Then $g(a) = g(b) = 0$. Rolle's theorem gives $c$ with $g'(c) = 0$, i.e., $f'(c) = \frac{f(b) - f(a)}{b - a}$.
:::

:::{tab-item} Lean 4
```lean
theorem mean_value_theorem (f f' : ℝ → ℝ) (a b : ℝ) (hab : a < b)
    (hcont : ContinuousOn f (Set.Icc a b))
    (hderiv : ∀ x ∈ Set.Ioo a b, HasDerivAt f (f' x) x) :
    ∃ c ∈ Set.Ioo a b, f' c = (f b - f a) / (b - a) := by
  exact exists_hasDerivAt_eq_slope f f' hab hcont hderiv
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T18_MeanValueTheorem

theorem T18_mean_value_theorem(f: Real -> Real,
    f_prime: Real -> Real, a: Real, b: Real)
    -> a < b => ContinuousOn(f, Set.Icc(a, b))
    => (forall x: Real, Set.Ioo(a, b)(x)
       => RA.has_deriv_at(f, f_prime(x), x))
    => exists c: Real, Set.Ioo(a, b)(c)
       and f_prime(c) = (f(b) - f(a)) / (b - a):
    assume hab: a < b
    assume hcont: ContinuousOn(f, Set.Icc(a, b))
    assume hderiv: forall x: Real,
        Set.Ioo(a, b)(x) => RA.has_deriv_at(f, f_prime(x), x)
    show exists c: Real, Set.Ioo(a, b)(c)
        and f_prime(c) = (f(b) - f(a)) / (b - a):
        lean {
  -- Define auxiliary: g(x) = f(x) - slope*x
  set slope := (f b - f a) / (b - a) with slope_def
  set g := fun x => f x - slope * x with g_def
  have hab_ne : b - a ≠ 0 := ne_of_gt (sub_pos.mpr hab)
  -- g(a) = g(b)
  have hg_eq : g a = g b := by
    simp only [g_def, slope_def]; field_simp; ring
  -- g is continuous on [a,b]
  have hg_cont : ContinuousOn g (Set.Icc a b) :=
    hcont.sub (continuousOn_const.mul continuousOn_id)
  -- g is differentiable on (a,b) with g'(x) = f'(x) - slope
  have hg_deriv : ∀ x ∈ Set.Ioo a b,
      HasDerivAt g (f_prime x - slope) x := by
    intro x hx
    have hf := Analysis101.has_deriv_at_iff_HasDerivAt.mp
      (hderiv x hx)
    exact hf.sub ((hasDerivAt_id x).const_mul slope
      |>.congr_deriv (by ring))
  -- Rolle's theorem: exists c with g'(c) = 0
  obtain ⟨c, hc_mem, hc_zero⟩ :=
    exists_hasDerivAt_eq_zero hab hg_cont hg_eq hg_deriv
  -- g'(c) = 0 means f'(c) = slope
  exact ⟨c, hc_mem, by linarith⟩
        }
```

*T18b is the only proof where v0 exceeds Lean in size — the lean escape contains the full Rolle's theorem argument including auxiliary function construction.*
:::

::::

## T19: Darboux's Theorem (Abbott 5.2.7)

If $f$ is differentiable on $[a,b]$ and $m$ is between $f'(a)$ and $f'(b)$, then $f'(c) = m$ for some $c \in (a,b)$.

::::{tab-set}

:::{tab-item} English
Consider $g(x) = f(x) - mx$. Then $g'(a) < 0 < g'(b)$ (or vice versa). The extreme value theorem gives an interior extremum $c$ of $g$ on $[a,b]$. At that point $g'(c) = 0$, so $f'(c) = m$.
:::

:::{tab-item} Lean 4
```lean
theorem darboux (f f' : ℝ → ℝ) (a b m : ℝ) (hab : a ≤ b)
    (hderiv : ∀ x ∈ Set.Icc a b, HasDerivAt f (f' x) x)
    (hm : (f' a < m ∧ m < f' b) ∨ (m < f' a ∧ f' b < m)) :
    ∃ c ∈ Set.Ioo a b, f' c = m := by
  rcases hm with ⟨hma, hmb⟩ | ⟨hma, hmb⟩
  · exact intermediate_value_hasDerivAt hab hderiv hma hmb
  · exact intermediate_value_hasDerivAt' hab hderiv hma hmb
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T19_Darboux

theorem T19_darboux(f: Real -> Real, f_prime: Real -> Real,
    a: Real, b: Real, m: Real)
    -> a <= b
    => (forall x: Real, Set.Icc(a, b)(x)
       => RA.has_deriv_at(f, f_prime(x), x))
    => (f_prime(a) < m and m < f_prime(b))
       or (m < f_prime(a) and f_prime(b) < m)
    => exists c: Real, Set.Ioo(a, b)(c) and f_prime(c) = m:
    assume hab: a <= b
    assume hderiv: forall x: Real,
        Set.Icc(a, b)(x) => RA.has_deriv_at(f, f_prime(x), x)
    assume hm: (f_prime(a) < m and m < f_prime(b))
        or (m < f_prime(a) and f_prime(b) < m)
    show exists c: Real, Set.Ioo(a, b)(c) and f_prime(c) = m:
        cases hm:
            case inl(h):
                cases h as (hma, hmb):
                    exact RA.darboux(hab, hderiv, hma, hmb)
            case inr(h):
                cases h as (hma, hmb):
                    exact RA.darboux_symm(hab, hderiv, hma, hmb)
```
:::

::::
