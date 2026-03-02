import Mathlib.Order.Bounds.Basic
import Mathlib.Analysis.SpecificLimits.Basic

/-!
# Analysis101 — Ch1: The Real Numbers

Abbrevs mapping Abbott's Ch1 vocabulary to Mathlib.
Covers: bounded sets, supremum/infimum, upper/lower bounds, LUB/GLB.
-/

namespace Analysis101

-- Def 1.3.1: Bounded sets
abbrev bounded_above (S : Set ℝ) : Prop := BddAbove S
abbrev bounded_below (S : Set ℝ) : Prop := BddBelow S

-- Def 1.3.1: Upper and lower bounds (membership form)
abbrev upper_bound (x : ℝ) (S : Set ℝ) : Prop := x ∈ upperBounds S
abbrev lower_bound (x : ℝ) (S : Set ℝ) : Prop := x ∈ lowerBounds S

-- Def 1.3.2: Supremum (least upper bound)
noncomputable abbrev supremum (S : Set ℝ) : ℝ := sSup S
abbrev is_lub (S : Set ℝ) (a : ℝ) : Prop := IsLUB S a

-- Def 1.3.4: Infimum (greatest lower bound)
noncomputable abbrev infimum (S : Set ℝ) : ℝ := sInf S
abbrev is_glb (S : Set ℝ) (a : ℝ) : Prop := IsGLB S a

-- Def 1.3.8: Maximum and minimum of a set
abbrev maximum (S : Set ℝ) (a : ℝ) : Prop := IsGreatest S a
abbrev minimum (S : Set ℝ) (a : ℝ) : Prop := IsLeast S a

-- Smoke tests
#check @bounded_above
#check @bounded_below
#check @upper_bound
#check @lower_bound
#check @supremum
#check @infimum
#check @is_lub
#check @is_glb
#check @maximum
#check @minimum

end Analysis101
