import Mathlib.Topology.Algebra.InfiniteSum.Basic
import Mathlib.Order.Monotone.Basic
import Mathlib.Analysis.SpecificLimits.Basic

/-!
# Analysis101 — Ch2: Sequences and Series

Definitions mapping Abbott's Ch2 vocabulary to Mathlib.
Covers: convergence (ε-N), Cauchy sequences.

Bridge theorems proving equivalence to Mathlib formulations
are in `V0.Bridge.Convergence`.
-/

namespace Analysis101

/-- Abbott ε–N convergence for real sequences (Def 2.2.3). -/
def tends_to (u : ℕ → ℝ) (a : ℝ) : Prop :=
  ∀ ε > 0, ∃ N : ℕ, ∀ n ≥ N, |u n - a| < ε

/-- Abbott ε–N Cauchy predicate for real sequences (Def 2.6.1). -/
def is_cauchy (u : ℕ → ℝ) : Prop :=
  ∀ ε > 0, ∃ N : ℕ, ∀ m ≥ N, ∀ n ≥ N, |u m - u n| < ε

-- Def 2.4.4: Monotone and antitone sequences
abbrev monotone (f : ℕ → ℝ) : Prop := Monotone f
abbrev antitone (f : ℕ → ℝ) : Prop := Antitone f

-- Def 2.7.1: Summable series and their sums
abbrev summable (f : ℕ → ℝ) : Prop := Summable f
abbrev has_sum (f : ℕ → ℝ) (a : ℝ) : Prop := HasSum f a

-- Def 2.2.3: Convergent sequence (existence of limit)
def convergent (u : ℕ → ℝ) : Prop := ∃ a, tends_to u a

-- Def 2.3.1: Bounded sequence
def bounded_sequence (u : ℕ → ℝ) : Prop := ∃ M > 0, ∀ n, |u n| ≤ M

-- Def 2.7.2: Absolute convergence
def absolute_convergence (f : ℕ → ℝ) : Prop := Summable (fun n => |f n|)

-- Smoke tests
#check @tends_to
#check @is_cauchy
#check @monotone
#check @antitone
#check @summable
#check @has_sum
#check @convergent
#check @bounded_sequence
#check @absolute_convergence

end Analysis101
