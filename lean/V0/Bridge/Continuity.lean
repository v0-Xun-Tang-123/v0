import V0.Bridge.Convergence
import V0.Bridge.Topology
import V0.Analysis101.Continuity
import Mathlib.Topology.Order.IntermediateValue

/-!
# Bridge: Continuity and uniform continuity ↔ Mathlib
Abbott: Def 4.3.1 (continuity at point), Def 4.4.5 (uniform continuity), Thm 4.5.1 (IVT)
Manifest entries: continuous_at, uniform_continuous_on, intermediate_value_theorem
-/

namespace Analysis101

theorem continuous_at_iff_ContinuousAt {f : ℝ → ℝ} {a : ℝ} :
    continuous_at f a ↔ ContinuousAt f a := by
  simpa [continuous_at, Real.dist_eq] using (Metric.continuousAt_iff (f := f) (a := a)).symm

theorem uniform_continuous_on_iff_UniformContinuousOn {f : ℝ → ℝ} {S : Set ℝ} :
    uniform_continuous_on f S ↔ UniformContinuousOn f S := by
  simpa [uniform_continuous_on, Real.dist_eq] using
    (Metric.uniformContinuousOn_iff (f := f) (s := S)).symm

/-- Abbott Theorem 4.5.1: Intermediate Value Theorem.
    If f is continuous on [a,b] and v is between f(a) and f(b),
    then there exists c ∈ [a,b] with f(c) = v. -/
theorem intermediate_value_theorem {f : ℝ → ℝ} {a b v : ℝ}
    (hab : a ≤ b) (hf : ContinuousOn f (Set.Icc a b))
    (hav : f a ≤ v) (hvb : v ≤ f b) :
    ∃ c ∈ Set.Icc a b, f c = v :=
  intermediate_value_Icc hab hf ⟨hav, hvb⟩

/-- Abbott Theorem 4.5.1 (symmetric direction): IVT when f(b) ≤ v ≤ f(a).
    Applies IVT to −f to recover the symmetric case. -/
theorem intermediate_value_theorem_symm {f : ℝ → ℝ} {a b v : ℝ}
    (hab : a ≤ b) (hf : ContinuousOn f (Set.Icc a b))
    (hav : v ≤ f a) (hvb : f b ≤ v) :
    ∃ c ∈ Set.Icc a b, f c = v := by
  have hf' : ContinuousOn (fun x => -f x) (Set.Icc a b) := hf.neg
  have h := intermediate_value_Icc hab hf' ⟨neg_le_neg hav, neg_le_neg hvb⟩
  obtain ⟨c, hc, hfc⟩ := h
  exact ⟨c, hc, by linarith⟩

/-- Abbott Thm 4.4.2: Extreme Value Theorem.
    Continuous f on compact K attains a maximum. -/
theorem extreme_value_max {f : ℝ → ℝ} {K : Set ℝ}
    (hK : is_compact K) (hne : K.Nonempty) (hf : ContinuousOn f K) :
    ∃ x ∈ K, ∀ y ∈ K, f y ≤ f x :=
  (is_compact_iff_IsCompact.mp hK).exists_isMaxOn hne hf

/-- Abbott Thm 4.4.2: Extreme Value Theorem.
    Continuous f on compact K attains a minimum. -/
theorem extreme_value_min {f : ℝ → ℝ} {K : Set ℝ}
    (hK : is_compact K) (hne : K.Nonempty) (hf : ContinuousOn f K) :
    ∃ x ∈ K, ∀ y ∈ K, f x ≤ f y :=
  (is_compact_iff_IsCompact.mp hK).exists_isMinOn hne hf

/-- Abbott Thm 4.4.8: Heine–Cantor Theorem.
    Continuous on compact implies uniformly continuous. -/
theorem heine_cantor {f : ℝ → ℝ} {K : Set ℝ}
    (hK : is_compact K) (hf : ContinuousOn f K) :
    uniform_continuous_on f K := by
  rw [uniform_continuous_on_iff_UniformContinuousOn]
  exact (is_compact_iff_IsCompact.mp hK).uniformContinuousOn_of_continuous hf

/-- Abbott Thm 4.3.2: Continuity preserves convergent sequences.
    If f is continuous at a and xn → a, then f(xn) → f(a). -/
theorem continuity_preserves_limits {f : ℝ → ℝ} {x : ℕ → ℝ} {a : ℝ}
    (hf : continuous_at f a) (hx : tends_to x a) :
    tends_to (fun n => f (x n)) (f a) := by
  rw [tends_to_iff_tendsto] at hx ⊢
  rw [continuous_at_iff_ContinuousAt] at hf
  exact hf.tendsto.comp hx

/-- Abbott Def 4.2.1: functional limit ↔ Tendsto on punctured nhds. -/
theorem functional_limit_iff_tendsto {f : ℝ → ℝ} {a L : ℝ} :
    functional_limit f a L ↔ Filter.Tendsto f (nhdsWithin a {a}ᶜ) (nhds L) := by
  rw [Metric.tendsto_nhdsWithin_nhds]
  simp only [Set.mem_compl_iff, Set.mem_singleton_iff, functional_limit]
  constructor
  · intro h ε hε
    obtain ⟨δ, hδ, hf⟩ := h ε hε
    refine ⟨δ, hδ, fun {y} hne hdist => ?_⟩
    rw [Real.dist_eq]
    exact hf y (abs_pos.mpr (sub_ne_zero.mpr hne)) (by rwa [Real.dist_eq] at hdist)
  · intro h ε hε
    obtain ⟨δ, hδ, hf⟩ := h ε hε
    exact ⟨δ, hδ, fun x hpos hlt => by
      have hne : x ≠ a := by
        intro heq; rw [heq, sub_self, abs_zero] at hpos; exact lt_irrefl _ hpos
      have := hf hne (by rwa [Real.dist_eq])
      rwa [Real.dist_eq] at this⟩

/-- Abbott Thm 4.3.2(iii): Sequential characterization of continuity.
    f is ε-δ continuous at a iff for every sequence xₙ → a, f(xₙ) → f(a). -/
theorem sequential_continuity_iff {f : ℝ → ℝ} {a : ℝ} :
    continuous_at f a ↔
      ∀ (x : ℕ → ℝ), tends_to x a → tends_to (fun n => f (x n)) (f a) := by
  constructor
  · exact fun h x hx => continuity_preserves_limits h hx
  · intro h
    rw [continuous_at_iff_ContinuousAt, ContinuousAt, Filter.tendsto_iff_seq_tendsto]
    intro x hx
    have : tends_to x a := tends_to_iff_tendsto.mpr hx
    have := h x this
    exact tends_to_iff_tendsto.mp this

/-- Abbott Thm 4.4.1: Continuous image of compact is compact. -/
theorem compact_image {f : ℝ → ℝ} {K : Set ℝ}
    (hK : is_compact K) (hf : ContinuousOn f K) :
    is_compact (f '' K) :=
  is_compact_iff_IsCompact.mpr
    ((is_compact_iff_IsCompact.mp hK).image_of_continuousOn hf)

/-- Abbott Thm 4.3.9: Composition of continuous functions is continuous. -/
theorem continuous_composition {f g : ℝ → ℝ}
    (hf : Continuous f) (hg : Continuous g) :
    Continuous (f ∘ g) :=
  hf.comp hg

-- Smoke tests
#check @continuous_at_iff_ContinuousAt
#check @uniform_continuous_on_iff_UniformContinuousOn
#check @intermediate_value_theorem
#check @intermediate_value_theorem_symm
#check @extreme_value_max
#check @extreme_value_min
#check @heine_cantor
#check @continuity_preserves_limits
#check @functional_limit_iff_tendsto
#check @sequential_continuity_iff
#check @compact_image
#check @continuous_composition

end Analysis101
