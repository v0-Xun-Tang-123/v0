import V0.Analysis101.Reals

/-!
# Bridge: Bounds ↔ explicit quantifiers
Abbott: Def 1.3.2 (least upper bound), Def 1.3.4 (greatest lower bound)
Manifest entries: is_lub, is_glb (abbrevs — these bridges unfold to quantifier form)
-/

namespace Analysis101

/-- Unfold is_lub (= IsLUB) to explicit quantifier form matching Abbott's definition. -/
theorem is_lub_iff {S : Set ℝ} {s : ℝ} :
    is_lub S s ↔ (∀ x, x ∈ S → x ≤ s) ∧ (∀ b, (∀ x, x ∈ S → x ≤ b) → s ≤ b) := by
  simp [is_lub, IsLUB, IsLeast, upperBounds, lowerBounds]

/-- Unfold is_glb (= IsGLB) to explicit quantifier form matching Abbott's definition. -/
theorem is_glb_iff {S : Set ℝ} {s : ℝ} :
    is_glb S s ↔ (∀ x, x ∈ S → s ≤ x) ∧ (∀ b, (∀ x, x ∈ S → b ≤ x) → b ≤ s) := by
  simp [is_glb, IsGLB, IsGreatest, lowerBounds, upperBounds]

/-- Abbott Lemma 1.3.8: ε-characterization of supremum.
    s = sup A iff s is an upper bound and for every ε > 0 there is a ∈ A with s - ε < a. -/
theorem sup_epsilon_iff {S : Set ℝ} {s : ℝ} :
    is_lub S s ↔ (∀ x ∈ S, x ≤ s) ∧ (∀ ε > 0, ∃ x ∈ S, s - ε < x) := by
  constructor
  · intro h
    refine ⟨fun x hx => h.1 hx, fun ε hε => ?_⟩
    by_contra habs
    push_neg at habs
    have : s ≤ s - ε := h.2 habs
    linarith
  · intro ⟨hub, heps⟩
    refine ⟨hub, fun b hb => ?_⟩
    by_contra habs
    push_neg at habs
    obtain ⟨x, hxS, hlt⟩ := heps (s - b) (by linarith)
    linarith [hb hxS]

/-- Abbott Thm 1.4.2: Archimedean Property.
    For every real x, there exists n ∈ ℕ with x < n. -/
theorem archimedean_nat (x : ℝ) : ∃ n : ℕ, x < ↑n :=
  exists_nat_gt x

/-- Abbott Thm 1.4.3: Density of Q in R.
    Between any two reals there is a rational. -/
theorem density_rationals {a b : ℝ} (hab : a < b) : ∃ q : ℚ, a < ↑q ∧ ↑q < b :=
  exists_rat_btwn hab

-- Smoke tests
#check @is_lub_iff
#check @is_glb_iff
#check @sup_epsilon_iff
#check @archimedean_nat
#check @density_rationals

end Analysis101
