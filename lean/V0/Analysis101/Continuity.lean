import Mathlib.Analysis.Calculus.Deriv.Basic
import Mathlib.Topology.ContinuousOn

/-!
# Analysis101 — Ch4: Functional Limits and Continuity

Definitions mapping Abbott's Ch4 vocabulary to Mathlib.
Covers: continuity at a point (ε-δ), uniform continuity on a set,
derivative (difference quotient).

Bridge theorems proving equivalence to Mathlib formulations
are in `V0.Bridge.Continuity` and `V0.Bridge.Calculus`.
-/

namespace Analysis101

/-- Abbott ε–δ continuity at a point for functions ℝ → ℝ (Def 4.3.1). -/
def continuous_at (f : ℝ → ℝ) (a : ℝ) : Prop :=
  ∀ ε > 0, ∃ δ > 0, ∀ x, |x - a| < δ → |f x - f a| < ε

/-- Abbott ε–δ uniform continuity on a set S ⊆ ℝ (Def 4.4.5). -/
def uniform_continuous_on (f : ℝ → ℝ) (S : Set ℝ) : Prop :=
  ∀ ε > 0, ∃ δ > 0, ∀ x ∈ S, ∀ y ∈ S, |x - y| < δ → |f x - f y| < ε

/-- Abbott "difference quotient tends to f'" derivative notion (Def 5.2.1). -/
def has_deriv_at (f : ℝ → ℝ) (f' : ℝ) (a : ℝ) : Prop :=
  Filter.Tendsto (fun t : ℝ => t⁻¹ • (f (a + t) - f a)) (nhdsWithin 0 ({0}ᶜ)) (nhds f')

-- Def 4.3.1 (global): Continuous functions
abbrev continuous (f : ℝ → ℝ) : Prop := Continuous f
abbrev continuous_on (f : ℝ → ℝ) (S : Set ℝ) : Prop := ContinuousOn f S

-- Def 5.2.1 (global): Differentiable functions
abbrev differentiable_at (f : ℝ → ℝ) (x : ℝ) : Prop := DifferentiableAt ℝ f x
abbrev differentiable_on (f : ℝ → ℝ) (S : Set ℝ) : Prop := DifferentiableOn ℝ f S

-- Def 4.2.1: Functional limit (Abbott)
def functional_limit (f : ℝ → ℝ) (a L : ℝ) : Prop :=
  ∀ ε > 0, ∃ δ > 0, ∀ x, 0 < |x - a| → |x - a| < δ → |f x - L| < ε

-- Smoke tests
#check @continuous_at
#check @uniform_continuous_on
#check @has_deriv_at
#check @continuous
#check @continuous_on
#check @differentiable_at
#check @differentiable_on
#check @functional_limit

end Analysis101
