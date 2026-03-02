import V0.Analysis101.Sequences
import Mathlib.Topology.MetricSpace.Cauchy
import Mathlib.Topology.Order.MonotoneConvergence
import Mathlib.Topology.MetricSpace.Sequences
import Mathlib.Analysis.Normed.Group.InfiniteSum
import Mathlib.Analysis.SpecificLimits.Normed

/-!
# Bridge: Sequence convergence and Cauchy ↔ Mathlib
Abbott: Def 2.2.3 (convergence), Def 2.6.1 (Cauchy), Thm 2.2.7 (limit unique),
        Thm 2.4.2 (monotone convergence)
Manifest entries: tends_to, is_cauchy, limit_unique, monotone_convergence_seq
-/

namespace Analysis101

theorem tends_to_iff_tendsto {u : ℕ → ℝ} {a : ℝ} :
    tends_to u a ↔ Filter.Tendsto u Filter.atTop (nhds a) := by
  simpa [tends_to, Real.dist_eq] using (Metric.tendsto_atTop (u := u) (a := a)).symm

theorem is_cauchy_iff_cauchySeq {u : ℕ → ℝ} :
    is_cauchy u ↔ CauchySeq u := by
  simpa [is_cauchy, Real.dist_eq] using (Metric.cauchySeq_iff (u := u)).symm

/-- Abbott Theorem 2.4.2: Monotone Convergence Theorem.
    A bounded monotone sequence converges to its supremum. -/
theorem monotone_convergence_seq {u : ℕ → ℝ}
    (hmono : Monotone u) (hbdd : BddAbove (Set.range u)) :
    tends_to u (⨆ n, u n) := by
  rw [tends_to_iff_tendsto]
  exact tendsto_atTop_ciSup hmono hbdd

/-- Abbott Theorem 2.2.7: Uniqueness of Limits.
    If a sequence converges, then the limit is unique. -/
theorem limit_unique {u : ℕ → ℝ} {a b : ℝ}
    (ha : tends_to u a) (hb : tends_to u b) : a = b := by
  rw [tends_to_iff_tendsto] at ha hb
  exact tendsto_nhds_unique ha hb

/-- Abbott Thm 2.6.4: Cauchy Criterion.
    Every Cauchy sequence in ℝ converges. -/
theorem cauchy_convergent {u : ℕ → ℝ} (h : is_cauchy u) :
    ∃ a : ℝ, tends_to u a := by
  rw [is_cauchy_iff_cauchySeq] at h
  exact ⟨_, tends_to_iff_tendsto.mpr h.tendsto_limUnder⟩

/-- Abbott Thm 2.3.3 (sum): Algebraic Limit Theorem.
    If u → a and v → b then (u + v) → (a + b). -/
theorem alt_sum {u v : ℕ → ℝ} {a b : ℝ}
    (hu : tends_to u a) (hv : tends_to v b) :
    tends_to (fun n => u n + v n) (a + b) := by
  rw [tends_to_iff_tendsto] at hu hv ⊢
  exact hu.add hv

/-- Abbott Thm 2.3.3 (product): Algebraic Limit Theorem.
    If u → a and v → b then (u · v) → (a · b). -/
theorem alt_product {u v : ℕ → ℝ} {a b : ℝ}
    (hu : tends_to u a) (hv : tends_to v b) :
    tends_to (fun n => u n * v n) (a * b) := by
  rw [tends_to_iff_tendsto] at hu hv ⊢
  exact hu.mul hv

/-- Abbott Thm 2.3.4: Order Limit Theorem.
    If u → a and v → b and u(n) ≤ v(n) for all n, then a ≤ b. -/
theorem order_limit {u v : ℕ → ℝ} {a b : ℝ}
    (hu : tends_to u a) (hv : tends_to v b)
    (hle : ∀ n, u n ≤ v n) : a ≤ b := by
  rw [tends_to_iff_tendsto] at hu hv
  exact le_of_tendsto_of_tendsto hu hv (Filter.eventually_atTop.mpr ⟨0, fun n _ => hle n⟩)

/-- Abbott Thm 2.3.3 (cor): Squeeze Theorem.
    If a(n) ≤ b(n) ≤ c(n) and a → L and c → L, then b → L. -/
theorem squeeze_theorem {a b c : ℕ → ℝ} {L : ℝ}
    (hab : ∀ n, a n ≤ b n) (hbc : ∀ n, b n ≤ c n)
    (ha : tends_to a L) (hc : tends_to c L) :
    tends_to b L := by
  rw [tends_to_iff_tendsto] at ha hc ⊢
  exact tendsto_of_tendsto_of_tendsto_of_le_of_le ha hc hab hbc

/-- Abbott Example 2.2.4: 1/n → 0.
    The sequence (1/n) converges to 0. -/
theorem one_over_n_tendsto_zero :
    tends_to (fun n => (1 : ℝ) / (n : ℝ)) 0 := by
  rw [tends_to_iff_tendsto]
  simp only [one_div]
  exact tendsto_inv_atTop_zero.comp tendsto_natCast_atTop_atTop

/-- Helper: monotone ℕ implies a(n) ≤ a(n+k) -/
private theorem mono_add {a : ℕ → ℝ} (ha : ∀ n, a n ≤ a (n + 1)) (n k : ℕ) :
    a n ≤ a (n + k) := by
  induction k with
  | zero => exact le_refl _
  | succ k ih => exact le_trans ih (ha (n + k))

/-- Helper: antitone ℕ implies a(n+k) ≤ a(n) -/
private theorem anti_add {b : ℕ → ℝ} (hb : ∀ n, b (n + 1) ≤ b n) (n k : ℕ) :
    b (n + k) ≤ b n := by
  induction k with
  | zero => exact le_refl _
  | succ k ih => exact le_trans (hb (n + k)) ih

/-- Abbott Thm 1.4.1: Nested Interval Property.
    If [a_n, b_n] are nested closed intervals (a monotone, b antitone,
    a_n ≤ b_n), then ∃ x ∈ ⋂ [a_n, b_n]. -/
theorem nested_interval {a b : ℕ → ℝ}
    (hab : ∀ n, a n ≤ b n)
    (ha_mono : ∀ n, a n ≤ a (n + 1))
    (hb_anti : ∀ n, b (n + 1) ≤ b n) :
    ∃ x : ℝ, ∀ n, a n ≤ x ∧ x ≤ b n := by
  -- For any m, n: a m ≤ b n
  have hab_cross : ∀ m n, a m ≤ b n := by
    intro m n
    calc a m ≤ a (m + n) := mono_add ha_mono m n
      _ ≤ b (m + n) := hab _
      _ ≤ b n := by rw [Nat.add_comm]; exact anti_add hb_anti n m
  have ha_bdd : BddAbove (Set.range a) := by
    refine ⟨b 0, ?_⟩; rintro _ ⟨n, rfl⟩; exact hab_cross n 0
  use sSup (Set.range a)
  intro n
  exact ⟨le_csSup ha_bdd ⟨n, rfl⟩,
         csSup_le (Set.range_nonempty a) (fun _ ⟨m, hm⟩ => hm ▸ hab_cross m n)⟩

/-- Abbott Thm 2.5.5: Bolzano-Weierstrass.
    Every bounded sequence has a convergent subsequence. -/
theorem bolzano_weierstrass {x : ℕ → ℝ} {lo hi : ℝ}
    (hlo : lo ≤ hi)
    (hbnd : ∀ n, lo ≤ x n ∧ x n ≤ hi) :
    ∃ φ : ℕ → ℕ, StrictMono φ ∧ ∃ a : ℝ, tends_to (fun n => x (φ n)) a := by
  have hK : IsCompact (Set.Icc lo hi) := isCompact_Icc
  have hmem : ∀ n, x n ∈ Set.Icc lo hi := fun n => ⟨(hbnd n).1, (hbnd n).2⟩
  obtain ⟨a, _, φ, hφ_mono, hφ_conv⟩ := hK.tendsto_subseq hmem
  exact ⟨φ, hφ_mono, a, tends_to_iff_tendsto.mpr hφ_conv⟩

/-- A sequence is convergent iff it tends to some limit in Mathlib's sense. -/
theorem convergent_iff_exists_tendsto {u : ℕ → ℝ} :
    convergent u ↔ ∃ a, Filter.Tendsto u Filter.atTop (nhds a) := by
  simp [convergent, tends_to_iff_tendsto]

/-- Abbott bounded sequence ↔ Mathlib bounded range. -/
theorem bounded_sequence_iff {u : ℕ → ℝ} :
    bounded_sequence u ↔ Bornology.IsBounded (Set.range u) := by
  constructor
  · rintro ⟨M, hMpos, hM⟩
    rw [Metric.isBounded_range_iff]
    refine ⟨2 * M, fun n m => ?_⟩
    calc dist (u n) (u m) ≤ dist (u n) 0 + dist 0 (u m) := dist_triangle _ 0 _
      _ = ‖u n‖ + ‖u m‖ := by rw [dist_zero_right, dist_zero_left]
      _ = |u n| + |u m| := by rw [Real.norm_eq_abs, Real.norm_eq_abs]
      _ ≤ M + M := by linarith [hM n, hM m]
      _ = 2 * M := by ring
  · intro h
    rw [Metric.isBounded_range_iff] at h
    obtain ⟨C, hC⟩ := h
    have hC0 : 0 ≤ C := by linarith [hC 0 0, dist_self (u 0)]
    refine ⟨C + |u 0| + 1, by linarith [abs_nonneg (u 0)], fun n => ?_⟩
    have hd := hC n 0
    rw [Real.dist_eq] at hd
    linarith [abs_sub_abs_le_abs_sub (u n) (u 0)]

/-- Absolute convergence (Σ|aₙ| converges) implies convergence (Σaₙ converges). -/
theorem absolute_convergence_implies_summable {f : ℕ → ℝ} (h : absolute_convergence f) :
    Summable f := by
  have : Summable (fun n => ‖f n‖) := by
    simp only [Real.norm_eq_abs]; exact h
  exact this.of_norm

/-- Abbott Thm 2.7.4: Comparison Test.
    If Σgₙ converges and ‖fₙ‖ ≤ gₙ, then Σfₙ converges. -/
theorem comparison_test {f g : ℕ → ℝ}
    (hg : Summable g) (hle : ∀ n, ‖f n‖ ≤ g n) :
    Summable f :=
  Summable.of_norm_bounded hg hle

/-- Geometric series converges when |r| < 1. -/
theorem geometric_series {r : ℝ} (hr : |r| < 1) :
    Summable (fun n => r ^ n) :=
  summable_geometric_of_abs_lt_one hr

-- Smoke tests
#check @tends_to_iff_tendsto
#check @is_cauchy_iff_cauchySeq
#check @limit_unique
#check @monotone_convergence_seq
#check @cauchy_convergent
#check @alt_sum
#check @alt_product
#check @order_limit
#check @squeeze_theorem
#check @one_over_n_tendsto_zero
#check @nested_interval
#check @convergent_iff_exists_tendsto
#check @bounded_sequence_iff
#check @absolute_convergence_implies_summable
#check @comparison_test
#check @geometric_series

end Analysis101
