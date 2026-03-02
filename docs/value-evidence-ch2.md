# Chapter 2 — Sequences and Series

Ten theorems from Abbott Chapter 2: convergence, algebraic limit theorems, and completeness.

*The v0 tabs are verified source (`--strict` mode, zero sorry). The English and Lean 4 tabs are approximate comparisons — not verified against Lean.*

## T5: Bolzano-Weierstrass (Abbott 2.5.5)

Every bounded sequence has a convergent subsequence.

::::{tab-set}

:::{tab-item} English
Given $(x_n)$ in $[\text{lo}, \text{hi}]$, bisect the interval repeatedly. One half always contains infinitely many terms. The midpoints converge; extract a subsequence from each half.
:::

:::{tab-item} Lean 4
```lean
theorem bolzano_weierstrass (x : ℕ → ℝ) (lo hi : ℝ) (hle : lo ≤ hi)
    (hbnd : ∀ n, lo ≤ x n ∧ x n ≤ hi) :
    ∃ φ : ℕ → ℕ, StrictMono φ ∧ ∃ a, Filter.Tendsto (x ∘ φ) Filter.atTop (nhds a) := by
  have hK : IsCompact (Set.Icc lo hi) := isCompact_Icc
  have hmem : ∀ n, x n ∈ Set.Icc lo hi := fun n => ⟨(hbnd n).1, (hbnd n).2⟩
  obtain ⟨a, _, φ, hφ_mono, hφ_tendsto⟩ :=
    hK.tendsto_subseq hmem
  exact ⟨φ, hφ_mono, a, hφ_tendsto⟩
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T5_BolzanoWeierstrass

theorem T5_bolzano_weierstrass(x: Nat -> Real, lo: Real, hi: Real)
    -> lo <= hi
    => (forall n: Nat, lo <= x(n) and x(n) <= hi)
    => exists phi: Nat -> Nat, StrictMono(phi)
       and exists a: Real, RA.tends_to(fun n => x(phi(n)), a):
    assume hlo: lo <= hi
    assume hbnd: forall n: Nat, lo <= x(n) and x(n) <= hi
    show exists phi: Nat -> Nat, StrictMono(phi)
        and exists a: Real, RA.tends_to(fun n => x(phi(n)), a):
        exact RA.bolzano_weierstrass(hlo, hbnd)
```
:::

::::

## T6: Cauchy Criterion (Abbott 2.6.4)

Every Cauchy sequence in $\mathbb{R}$ converges.

::::{tab-set}

:::{tab-item} English
A Cauchy sequence is bounded (take $N$ with terms within 1 of each other; finitely many terms before $N$). Bolzano-Weierstrass gives a convergent subsequence. The Cauchy condition forces the full sequence to the same limit.
:::

:::{tab-item} Lean 4
```lean
theorem cauchy_convergent (u : ℕ → ℝ) (hc : CauchySeq u) :
    ∃ a, Filter.Tendsto u Filter.atTop (nhds a) := by
  exact hc.tendsto_limUnder ▸ ⟨_, tendsto_nhds_limUnder hc⟩
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T6_CauchyCriterion

theorem T6_cauchy_criterion(u: Nat -> Real)
    -> RA.is_cauchy(u) => exists a: Real, RA.tends_to(u, a):
    assume hcauchy: RA.is_cauchy(u)
    show exists a: Real, RA.tends_to(u, a):
        exact RA.cauchy_convergent(hcauchy)
```
:::

::::

## T7a: Limit of 1/n → 0 (Abbott 2.2.4)

The sequence $(1/n)$ converges to 0.

::::{tab-set}

:::{tab-item} English
Given $\varepsilon > 0$, choose $N > 1/\varepsilon$ (Archimedean). For $n \geq N$: $|1/n - 0| = 1/n \leq 1/N < \varepsilon$.
:::

:::{tab-item} Lean 4
```lean
theorem one_over_n_tendsto_zero :
    Filter.Tendsto (fun n : ℕ => (1 : ℝ) / ↑n) Filter.atTop (nhds 0) := by
  exact tendsto_const_div_atTop_nhds_0_nat 1
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T7_OneOverN

theorem T7_one_over_n() -> RA.tends_to(fun n => 1 / n, 0):
    show RA.tends_to(fun n => 1 / n, 0):
        exact RA.one_over_n_tendsto_zero()
```
:::

::::

## T7b: Uniqueness of Limits (Abbott 2.2.7)

If $u_n \to a$ and $u_n \to b$, then $a = b$.

::::{tab-set}

:::{tab-item} English
For any $\varepsilon > 0$: $|a - b| \leq |a - u_n| + |u_n - b| < \varepsilon/2 + \varepsilon/2 = \varepsilon$. Since $\varepsilon$ is arbitrary, $a = b$.
:::

:::{tab-item} Lean 4
```lean
theorem unique_limit (u : ℕ → ℝ) (a b : ℝ)
    (ha : Filter.Tendsto u Filter.atTop (nhds a))
    (hb : Filter.Tendsto u Filter.atTop (nhds b)) :
    a = b := by
  exact tendsto_nhds_unique ha hb
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T7_UniqueLimit

theorem T7_unique_limit_proof(u: Nat -> Real, a: Real, b: Real)
    -> RA.tends_to(u, a) => RA.tends_to(u, b) => a = b:
    assume ha: RA.tends_to(u, a)
    assume hb: RA.tends_to(u, b)
    show a = b:
        apply RA.limit_unique
        exact ha
        exact hb
```
:::

::::

## T7c: Eventually Positive (Abbott Exercise 2.3.3)

If $u_n \to a$ and $a > 0$, then eventually $u_n > 0$.

::::{tab-set}

:::{tab-item} English
Since $u_n \to a$ and $a > 0$, choose $N$ so $|u_n - a| < a$ for $n \geq N$. Then $u_n > a - a = 0$.
:::

:::{tab-item} Lean 4
```lean
theorem eventually_pos (u : ℕ → ℝ) (a : ℝ)
    (hconv : Filter.Tendsto u Filter.atTop (nhds a)) (ha : 0 < a) :
    ∃ N, ∀ n, N ≤ n → 0 < u n := by
  have h1 := hconv (Ioo_mem_nhds (by linarith) (by linarith))
  rcases (Filter.eventually_atTop.mp h1) with ⟨N, hN⟩
  exact ⟨N, fun n hn => by have := (hN n hn).1; linarith⟩
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T7_ConvergentBounded

theorem T7_eventually_pos(u: Nat -> Real, a: Real)
    -> RA.tends_to(u, a) => a > 0
    => exists N: Nat, forall n: Nat, n >= N => u(n) > 0:
    assume hconv: RA.tends_to(u, a)
    assume ha: a > 0
    have h1: exists N: Nat, forall n: Nat, n >= N => abs(u(n) - a) < a:
        apply hconv
        exact ha
    show exists N: Nat, forall n: Nat, n >= N => u(n) > 0:
        lean {
  rcases h1 with ⟨N, hN⟩
  exact ⟨N, fun n hn => by linarith [abs_lt.mp (hN n hn)]⟩
        }
```

*Note: T7c uses a `lean { }` escape hatch for a linarith step that v0 does not yet have a native construct for. 7 of 21 proofs use escapes — all for inequality reasoning (linarith, norm_num, abs_lt).*
:::

::::

## T8: Algebraic Limit Theorem — Product (Abbott 2.3.3)

If $u_n \to a$ and $v_n \to b$, then $u_n v_n \to ab$.

::::{tab-set}

:::{tab-item} English
Write $u_n v_n - ab = u_n(v_n - b) + b(u_n - a)$. Since $u_n$ is convergent, it's bounded. Both terms go to 0.
:::

:::{tab-item} Lean 4
```lean
theorem alt_product (u v : ℕ → ℝ) (a b : ℝ)
    (hu : Filter.Tendsto u Filter.atTop (nhds a))
    (hv : Filter.Tendsto v Filter.atTop (nhds b)) :
    Filter.Tendsto (fun n => u n * v n) Filter.atTop (nhds (a * b)) := by
  exact hu.mul hv
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T8_ALTProduct

theorem T8_alt_product(u: Nat -> Real, v: Nat -> Real,
    a: Real, b: Real)
    -> RA.tends_to(u, a) => RA.tends_to(v, b)
    => RA.tends_to(fun n => u(n) * v(n), a * b):
    assume hu: RA.tends_to(u, a)
    assume hv: RA.tends_to(v, b)
    show RA.tends_to(fun n => u(n) * v(n), a * b):
        assume eps : Real
        assume eps_pos : eps > 0
        have h1 : (1 : Real) > 0:
            lean { norm_num }
        have h_bound := hu(1, h1)
        obtain N0, hN0 from h_bound
        have h_eps_v : eps / (2 * (abs(a) + 1)) > 0:
            lean { positivity }
        have h_eps_u : eps / (2 * (abs(b) + 1)) > 0:
            lean { positivity }
        have h_v := hv(eps / (2 * (abs(a) + 1)), h_eps_v)
        have h_u := hu(eps / (2 * (abs(b) + 1)), h_eps_u)
        obtain N1, hN1 from h_u
        obtain N2, hN2 from h_v
        use max(max(N0, N1), N2)
        assume n : Nat
        assume hn : n >= max(max(N0, N1), N2)
        lean {
  have hN0n := hN0 n (le_trans (le_trans (le_max_left N0 N1) (le_max_left _ N2)) hn)
  have hN1n := hN1 n (le_trans (le_trans (le_max_right N0 N1) (le_max_left _ N2)) hn)
  have hN2n := hN2 n (le_trans (le_max_right _ N2) hn)
  have hu_bdd : |u n| < |a| + 1 := by
    linarith [abs_sub_abs_le_abs_sub (u n) a, (abs_lt.mp hN0n).1, (abs_lt.mp hN0n).2]
  have heq : u n * v n - a * b = u n * (v n - b) + b * (u n - a) := by ring
  rw [heq]
  have aux1 : |u n| * |v n - b| < eps / 2 := by
    calc |u n| * |v n - b|
        ≤ (|a| + 1) * |v n - b| :=
          mul_le_mul_of_nonneg_right (le_of_lt hu_bdd) (abs_nonneg _)
      _ < (|a| + 1) * (eps / (2 * (|a| + 1))) :=
          mul_lt_mul_of_pos_left hN2n (by positivity)
      _ = eps / 2 := by field_simp
  have aux2 : |b| * |u n - a| < eps / 2 := by
    calc |b| * |u n - a|
        ≤ (|b| + 1) * |u n - a| :=
          mul_le_mul_of_nonneg_right (by linarith : |b| ≤ |b| + 1) (abs_nonneg _)
      _ < (|b| + 1) * (eps / (2 * (|b| + 1))) :=
          mul_lt_mul_of_pos_left hN1n (by positivity)
      _ = eps / 2 := by field_simp
  calc |u n * (v n - b) + b * (u n - a)|
      ≤ |u n * (v n - b)| + |b * (u n - a)| := abs_add_le _ _
    _ = |u n| * |v n - b| + |b| * |u n - a| := by rw [abs_mul, abs_mul]
    _ < eps / 2 + eps / 2 := add_lt_add aux1 aux2
    _ = eps := by ring
        }
```
:::

::::

## T9a: Algebraic Limit Theorem — Sum (Abbott 2.3.3)

If $u_n \to a$ and $v_n \to b$, then $u_n + v_n \to a + b$.

::::{tab-set}

:::{tab-item} English
$|(u_n + v_n) - (a + b)| \leq |u_n - a| + |v_n - b| < \varepsilon/2 + \varepsilon/2 = \varepsilon$.
:::

:::{tab-item} Lean 4
```lean
theorem alt_sum (u v : ℕ → ℝ) (a b : ℝ)
    (hu : Filter.Tendsto u Filter.atTop (nhds a))
    (hv : Filter.Tendsto v Filter.atTop (nhds b)) :
    Filter.Tendsto (fun n => u n + v n) Filter.atTop (nhds (a + b)) := by
  exact hu.add hv
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T9_ALTSum

theorem T9_alt_sum(u: Nat -> Real, v: Nat -> Real,
    a: Real, b: Real)
    -> RA.tends_to(u, a) => RA.tends_to(v, b)
    => RA.tends_to(fun n => u(n) + v(n), a + b):
    assume hu: RA.tends_to(u, a)
    assume hv: RA.tends_to(v, b)
    show RA.tends_to(fun n => u(n) + v(n), a + b):
        assume eps : Real
        assume eps_pos : eps > 0
        have h_half : eps / 2 > 0:
            lean { linarith }
        have h_u := hu(eps / 2, h_half)
        have h_v := hv(eps / 2, h_half)
        obtain N1, hN1 from h_u
        obtain N2, hN2 from h_v
        use max(N1, N2)
        assume n : Nat
        assume hn : n >= max(N1, N2)
        lean {
  have hN1n := hN1 n (le_trans (le_max_left N1 N2) hn)
  have hN2n := hN2 n (le_trans (le_max_right N1 N2) hn)
  have heq : (u n + v n) - (a + b) = (u n - a) + (v n - b) := by ring
  rw [heq]
  exact lt_of_le_of_lt (abs_add_le _ _) (by linarith)
        }
```
:::

::::

## T9b: Monotone Convergence Theorem (Abbott 2.4.2)

A bounded monotone sequence converges to its supremum.

::::{tab-set}

:::{tab-item} English
Let $s = \sup\{u_n\}$. Given $\varepsilon > 0$, $s - \varepsilon$ is not an upper bound, so $u_N > s - \varepsilon$ for some $N$. Monotonicity gives $s - \varepsilon < u_n \leq s$ for all $n \geq N$.
:::

:::{tab-item} Lean 4
```lean
theorem monotone_convergence (u : ℕ → ℝ) (hmono : Monotone u)
    (hbdd : BddAbove (Set.range u)) :
    Filter.Tendsto u Filter.atTop (nhds (iSup u)) := by
  exact tendsto_atTop_ciSup hmono hbdd
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T9_MonotoneConvergence

theorem T9_monotone_convergence(u: Nat -> Real)
    -> RA.monotone(u)
    => RA.bounded_above(Set.range(u))
    => RA.tends_to(u, iSup(u)):
    assume hmono: RA.monotone(u)
    assume hbdd: RA.bounded_above(Set.range(u))
    show RA.tends_to(u, iSup(u)):
        assume eps : Real
        assume eps_pos : eps > 0
        have h_near_sup : exists N: Nat, iSup(u) - eps < u(N):
            lean {
  exact (lt_ciSup_iff hbdd).mp (by linarith)
            }
        obtain N, hN from h_near_sup
        use N
        assume n : Nat
        assume hn : n >= N
        lean {
  have h_mono : u N ≤ u n := hmono hn
  have h_le_sup : u n ≤ ⨆ i, u i := le_ciSup hbdd n
  rw [abs_lt]
  constructor <;> linarith
        }
```
:::

::::

## T10: Order Limit Theorem (Abbott 2.3.4)

If $u_n \to a$, $v_n \to b$, and $u_n \leq v_n$ for all $n$, then $a \leq b$.

::::{tab-set}

:::{tab-item} English
Suppose $a > b$. Let $\varepsilon = (a - b)/2$. Eventually $u_n > a - \varepsilon = (a + b)/2$ and $v_n < b + \varepsilon = (a + b)/2$. But then $u_n > v_n$, contradicting $u_n \leq v_n$.
:::

:::{tab-item} Lean 4
```lean
theorem order_limit (u v : ℕ → ℝ) (a b : ℝ)
    (hu : Filter.Tendsto u Filter.atTop (nhds a))
    (hv : Filter.Tendsto v Filter.atTop (nhds b))
    (hle : ∀ n, u n ≤ v n) : a ≤ b := by
  exact le_of_tendsto_of_tendsto hu hv (eventually_of_forall hle)
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T10_OrderLimit

theorem T10_order_limit(u: Nat -> Real, v: Nat -> Real,
    a: Real, b: Real)
    -> RA.tends_to(u, a) => RA.tends_to(v, b)
    => (forall n: Nat, u(n) <= v(n)) => a <= b:
    assume hu: RA.tends_to(u, a)
    assume hv: RA.tends_to(v, b)
    assume hle: forall n: Nat, u(n) <= v(n)
    show a <= b:
        suffices h : not (b < a):
            lean { exact not_lt.mp h }
        assume h_contra : b < a
        have h_eps : (a - b) / 2 > 0:
            lean { linarith }
        have h_u := hu((a - b) / 2, h_eps)
        have h_v := hv((a - b) / 2, h_eps)
        obtain N1, hN1 from h_u
        obtain N2, hN2 from h_v
        lean {
  have h1 := hN1 (max N1 N2) (le_max_left N1 N2)
  have h2 := hN2 (max N1 N2) (le_max_right N1 N2)
  linarith [abs_lt.mp h1, abs_lt.mp h2, hle (max N1 N2)]
        }
```
:::

::::

## T11: Squeeze Theorem (Abbott 2.3.3 corollary)

If $a_n \leq b_n \leq c_n$ and $a_n \to L$ and $c_n \to L$, then $b_n \to L$.

::::{tab-set}

:::{tab-item} English
Given $\varepsilon > 0$, choose $N$ so $|a_n - L| < \varepsilon$ and $|c_n - L| < \varepsilon$ for $n \geq N$. Then $L - \varepsilon < a_n \leq b_n \leq c_n < L + \varepsilon$.
:::

:::{tab-item} Lean 4
```lean
theorem squeeze (a b c : ℕ → ℝ) (L : ℝ)
    (hab : ∀ n, a n ≤ b n) (hbc : ∀ n, b n ≤ c n)
    (ha : Filter.Tendsto a Filter.atTop (nhds L))
    (hc : Filter.Tendsto c Filter.atTop (nhds L)) :
    Filter.Tendsto b Filter.atTop (nhds L) := by
  exact tendsto_of_tendsto_of_tendsto_of_le_of_le ha hc
    (eventually_of_forall hab) (eventually_of_forall hbc)
```
:::

:::{tab-item} v0 (verified)
```
world abbott.analysis as RA
module MVP.T11_Squeeze

theorem T11_squeeze(a: Nat -> Real, b: Nat -> Real,
    c: Nat -> Real, L: Real)
    -> (forall n: Nat, a(n) <= b(n))
    => (forall n: Nat, b(n) <= c(n))
    => RA.tends_to(a, L) => RA.tends_to(c, L)
    => RA.tends_to(b, L):
    assume hab: forall n: Nat, a(n) <= b(n)
    assume hbc: forall n: Nat, b(n) <= c(n)
    assume ha: RA.tends_to(a, L)
    assume hc: RA.tends_to(c, L)
    show RA.tends_to(b, L):
        assume eps : Real
        assume eps_pos : eps > 0
        have h_a := ha(eps, eps_pos)
        have h_c := hc(eps, eps_pos)
        obtain N1, hN1 from h_a
        obtain N2, hN2 from h_c
        use max(N1, N2)
        assume n : Nat
        assume hn : n >= max(N1, N2)
        lean {
  have hN1n : N1 ≤ n := le_trans (le_max_left N1 N2) hn
  have hN2n : N2 ≤ n := le_trans (le_max_right N1 N2) hn
  have h1 := hN1 n hN1n
  have h2 := hN2 n hN2n
  exact abs_lt.mpr ⟨by linarith [(abs_lt.mp h1).1, hab n],
    by linarith [(abs_lt.mp h2).2, hbc n]⟩
        }
```
:::

::::
