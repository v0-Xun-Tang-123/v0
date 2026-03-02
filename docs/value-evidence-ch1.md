# Chapter 1 — The Real Numbers

Three theorems from Abbott Chapter 1: completeness and density properties of the reals.

*The v0 tabs are verified source (`--strict` mode, zero sorry). The English and Lean 4 tabs are approximate comparisons — not verified against Lean.*

## T1: Nested Interval Property (Abbott 1.4.1)

Nested closed intervals $[a_n, b_n]$ with $a_n \leq a_{n+1}$ and $b_{n+1} \leq b_n$ have nonempty intersection.

::::{tab-set}

:::{tab-item} English
The sequence $(a_n)$ is increasing and bounded above by any $b_m$, so it has a supremum $x$. By construction $a_n \leq x \leq b_n$ for all $n$.
:::

:::{tab-item} Lean 4
```lean
theorem nested_interval (a b : ℕ → ℝ)
    (hab : ∀ n, a n ≤ b n) (ha : ∀ n, a n ≤ a (n + 1))
    (hb : ∀ n, b (n + 1) ≤ b n) :
    ∃ x : ℝ, ∀ n, a n ≤ x ∧ x ≤ b n := by
  have hbdd : BddAbove (Set.range a) :=
    ⟨b 0, fun _ ⟨m, hm⟩ => hm ▸ le_trans (hab m)
      (Antitone.le_of_tendsto (antitone_nat_of_succ_le hb)
        tendsto_atTop m 0)⟩
  use iSup a
  intro n
  exact ⟨le_ciSup hbdd n,
    ciSup_le fun m => le_trans (Monotone.le_of_tendsto
      (monotone_nat_of_lt_succ (fun k => ha k)) m n |>.2)
      (hab (max m n))⟩
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T1_NestedInterval

theorem T1_nested_interval(a: Nat -> Real, b: Nat -> Real)
    -> (forall n: Nat, a(n) <= b(n))
    => (forall n: Nat, a(n) <= a(n + 1))
    => (forall n: Nat, b(n + 1) <= b(n))
    => exists x: Real, forall n: Nat, a(n) <= x and x <= b(n):
    assume hab: forall n: Nat, a(n) <= b(n)
    assume ha_mono: forall n: Nat, a(n) <= a(n + 1)
    assume hb_anti: forall n: Nat, b(n + 1) <= b(n)
    show exists x: Real, forall n: Nat, a(n) <= x and x <= b(n):
        exact RA.nested_interval(hab, ha_mono, hb_anti)
```
:::

::::

## T2: Archimedean Property (Abbott 1.4.2)

For every real $x$, there exists $n \in \mathbb{N}$ with $x < n$.

::::{tab-set}

:::{tab-item} English
The natural numbers are unbounded in $\mathbb{R}$. If they were bounded, their supremum $s$ would satisfy $s - 1 < n$ for some $n$, giving $s < n + 1$, a contradiction.
:::

:::{tab-item} Lean 4
```lean
theorem archimedean_nat (x : ℝ) : ∃ n : ℕ, x < ↑n := by
  exact exists_nat_gt x
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T2_Archimedean

theorem T2_archimedean(x: Real) -> exists n: Nat, x < n:
    show exists n: Nat, x < n:
        exact RA.archimedean_nat(x)
```
:::

::::

## T3: Density of Rationals (Abbott 1.4.3)

Between any two reals $a < b$ there is a rational $q$ with $a < q < b$.

::::{tab-set}

:::{tab-item} English
Choose $n$ with $1/n < b - a$ (Archimedean). Among the multiples $m/n$, one falls in $(a, b)$.
:::

:::{tab-item} Lean 4
```lean
theorem density_rationals (a b : ℝ) (hab : a < b) :
    ∃ q : ℚ, a < ↑q ∧ ↑q < b := by
  exact exists_rat_btwn hab
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T3_DensityRationals

theorem T3_density_rationals(a: Real, b: Real) -> a < b
    => exists q: Rat, a < q and q < b:
    assume hab: a < b
    show exists q: Rat, a < q and q < b:
        exact RA.density_rationals(hab)
```
:::

::::
