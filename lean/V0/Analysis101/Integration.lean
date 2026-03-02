import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus

/-!
# Analysis101 — Ch7-8: Integration (intervalIntegral-native slice)

Abbott: Ch7 (Riemann Integral), Ch8 (Additional Topics).
6 pedagogical aliases for Mathlib's intervalIntegral API.
Darboux/partition infrastructure deferred.
-/

namespace Analysis101

/-- Definite integral of f over [a,b] (Lebesgue measure). -/
noncomputable abbrev interval_integral (f : ℝ → ℝ) (a b : ℝ) : ℝ :=
  ∫ x in a..b, f x

/-- Integrability of f on [a,b] (Lebesgue measure, Abbott Def 7.2.1). -/
abbrev interval_integrable (f : ℝ → ℝ) (a b : ℝ) : Prop :=
  IntervalIntegrable f MeasureTheory.volume a b

/-- Orientation: ∫_b^a f = -∫_a^b f. -/
theorem integral_symm (f : ℝ → ℝ) (a b : ℝ) :
    ∫ x in b..a, f x = -(∫ x in a..b, f x) :=
  intervalIntegral.integral_symm a b

/-- FTC-1: d/dx ∫_a^x f(t)dt = f(x) when f is continuous (Abbott Thm 7.5.1). -/
theorem ftc1_deriv_integral (f : ℝ → ℝ) (hf : Continuous f) (a b : ℝ) :
    deriv (fun u => ∫ x in a..u, f x) b = f b :=
  Continuous.deriv_integral f hf a b

/-- FTC-2: ∫_a^b f' = f(b)-f(a), HasDerivAt version (Abbott Thm 7.5.3). -/
theorem ftc2_integral_eq_sub {f f' : ℝ → ℝ} {a b : ℝ}
    (hderiv : ∀ x ∈ Set.uIcc a b, HasDerivAt f (f' x) x)
    (hint : IntervalIntegrable f' MeasureTheory.volume a b) :
    ∫ y in a..b, f' y = f b - f a :=
  intervalIntegral.integral_eq_sub_of_hasDerivAt hderiv hint

/-- FTC-2: ∫_a^b (deriv f) = f(b)-f(a), DifferentiableAt version. -/
theorem ftc2_integral_deriv_eq_sub {f : ℝ → ℝ} {a b : ℝ}
    (hdiff : ∀ x ∈ Set.uIcc a b, DifferentiableAt ℝ f x)
    (hint : IntervalIntegrable (deriv f) MeasureTheory.volume a b) :
    ∫ y in a..b, deriv f y = f b - f a :=
  intervalIntegral.integral_deriv_eq_sub hdiff hint

-- Smoke tests
#check @interval_integral
#check @interval_integrable
#check @integral_symm
#check @ftc1_deriv_integral
#check @ftc2_integral_eq_sub
#check @ftc2_integral_deriv_eq_sub

end Analysis101
