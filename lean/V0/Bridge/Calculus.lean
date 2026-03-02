import V0.Bridge.Continuity
import Mathlib.Analysis.Calculus.LocalExtr.Rolle
import Mathlib.Analysis.Calculus.Deriv.MeanValue
import Mathlib.Analysis.Calculus.Darboux

/-!
# Bridge: Derivative and Rolle's theorem ↔ Mathlib
Abbott: Def 5.2.1 (derivative), Theorem 5.2.8 (Rolle's)
Manifest entries: has_deriv_at, rolle
-/

namespace Analysis101

theorem has_deriv_at_iff_HasDerivAt {f : ℝ → ℝ} {f' a : ℝ} :
    has_deriv_at f f' a ↔ HasDerivAt f f' a := by
  simpa [has_deriv_at] using (hasDerivAt_iff_tendsto_slope_zero (f := f) (f' := f') (x := a)).symm

/-- Abbott-style Rolle's theorem wrapper (HasDerivAt version). -/
theorem rolle_exists_deriv_eq_zero
    {f f' : ℝ → ℝ} {a b : ℝ}
    (hab : a < b)
    (hcont : ContinuousOn f (Set.Icc a b))
    (heq : f a = f b)
    (hderiv : ∀ x ∈ Set.Ioo a b, HasDerivAt f (f' x) x) :
    ∃ c ∈ Set.Ioo a b, f' c = 0 :=
  exists_hasDerivAt_eq_zero hab hcont heq hderiv

/-- Abbott Thm 5.2.3: Differentiable implies continuous.
    If f has a derivative at a, then f is continuous at a. -/
theorem differentiable_implies_continuous {f : ℝ → ℝ} {f' a : ℝ}
    (h : has_deriv_at f f' a) : continuous_at f a := by
  rw [has_deriv_at_iff_HasDerivAt] at h
  exact continuous_at_iff_ContinuousAt.mpr h.continuousAt

/-- Abbott Thm 5.3.3: Mean Value Theorem.
    If f is continuous on [a,b] and differentiable on (a,b), then
    there exists c ∈ (a,b) with f'(c) = (f(b) - f(a)) / (b - a). -/
theorem mean_value_theorem {f f' : ℝ → ℝ} {a b : ℝ}
    (hab : a < b)
    (hcont : ContinuousOn f (Set.Icc a b))
    (hderiv : ∀ x ∈ Set.Ioo a b, has_deriv_at f (f' x) x) :
    ∃ c ∈ Set.Ioo a b, f' c = (f b - f a) / (b - a) := by
  have hd : ∀ x ∈ Set.Ioo a b, HasDerivAt f (f' x) x := by
    intro x hx; exact has_deriv_at_iff_HasDerivAt.mp (hderiv x hx)
  exact exists_hasDerivAt_eq_slope f f' hab hcont hd

/-- Abbott Thm 5.2.5: Chain Rule.
    If g has derivative g' at a and f has derivative f' at g(a),
    then f ∘ g has derivative f' * g' at a. -/
theorem chain_rule {f g : ℝ → ℝ} {f' g' a : ℝ}
    (hg : has_deriv_at g g' a) (hf : has_deriv_at f f' (g a)) :
    has_deriv_at (fun x => f (g x)) (f' * g') a := by
  rw [has_deriv_at_iff_HasDerivAt] at hg hf ⊢
  exact hf.comp a hg

/-- Abbott Thm 5.2.7: Darboux's Theorem (Intermediate Value Property for Derivatives).
    If f is differentiable on [a,b] and f'(a) < m < f'(b),
    then there exists c ∈ (a,b) with f'(c) = m. -/
theorem darboux {f f' : ℝ → ℝ} {a b m : ℝ}
    (hab : a ≤ b)
    (hderiv : ∀ x ∈ Set.Icc a b, has_deriv_at f (f' x) x)
    (hma : f' a < m) (hmb : m < f' b) :
    ∃ c ∈ Set.Ioo a b, f' c = m := by
  have hd : ∀ x ∈ Set.Icc a b, HasDerivWithinAt f (f' x) (Set.Icc a b) x := by
    intro x hx
    exact (has_deriv_at_iff_HasDerivAt.mp (hderiv x hx)).hasDerivWithinAt
  have hmem := exists_hasDerivWithinAt_eq_of_gt_of_lt hab hd hma hmb
  rw [Set.mem_image] at hmem
  exact hmem

/-- Abbott Thm 5.2.7 (symmetric direction): Darboux when f'(a) > m > f'(b).
    Uses Mathlib's exists_hasDerivWithinAt_eq_of_lt_of_gt for the reversed case. -/
theorem darboux_symm {f f' : ℝ → ℝ} {a b m : ℝ}
    (hab : a ≤ b)
    (hderiv : ∀ x ∈ Set.Icc a b, has_deriv_at f (f' x) x)
    (hma : m < f' a) (hmb : f' b < m) :
    ∃ c ∈ Set.Ioo a b, f' c = m := by
  have hd : ∀ x ∈ Set.Icc a b, HasDerivWithinAt f (f' x) (Set.Icc a b) x := by
    intro x hx
    exact (has_deriv_at_iff_HasDerivAt.mp (hderiv x hx)).hasDerivWithinAt
  have hmem := exists_hasDerivWithinAt_eq_of_lt_of_gt hab hd hma hmb
  rw [Set.mem_image] at hmem
  exact hmem

-- Smoke tests
#check @has_deriv_at_iff_HasDerivAt
#check @rolle_exists_deriv_eq_zero
#check @differentiable_implies_continuous
#check @mean_value_theorem
#check @chain_rule
#check @darboux
#check @darboux_symm

end Analysis101
