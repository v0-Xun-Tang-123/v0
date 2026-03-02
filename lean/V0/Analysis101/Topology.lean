import Mathlib.Topology.Compactness.Compact
import Mathlib.Topology.Connected.Basic
import Mathlib.Topology.Perfect
import Mathlib.Topology.MetricSpace.Bounded

/-!
# Analysis101 — Ch3: Basic Topology of ℝ

Definitions mapping Abbott's Ch3 vocabulary to Mathlib.
Covers: compact sets (closed and bounded characterization).

Bridge theorem proving equivalence to Mathlib's `IsCompact`
is in `V0.Bridge.Topology`.
-/

namespace Analysis101

/-- Abbott "compact in ℝ" as "closed and bounded" (Theorem 3.3.4 / Heine-Borel). -/
def is_compact (S : Set ℝ) : Prop :=
  IsClosed S ∧ Bornology.IsBounded S

-- Def 3.2.1: Open and closed sets
abbrev is_open (S : Set ℝ) : Prop := IsOpen S
abbrev is_closed (S : Set ℝ) : Prop := IsClosed S

-- Def 3.2.7 / Def 3.2.11: Interior and closure
-- Note: `interior` and `closure` are already the Mathlib names.
-- No abbrev needed — they resolve directly via `import Mathlib`.

-- Def 3.4.1: Connected sets
abbrev is_connected (S : Set ℝ) : Prop := IsConnected S

-- Def 3.4.3: Perfect sets
abbrev is_perfect (S : Set ℝ) : Prop := Perfect S

-- Def 3.2.9: Dense sets
abbrev dense (S : Set ℝ) : Prop := Dense S

-- Def 3.2.5: Bounded subset of ℝ
def bounded (S : Set ℝ) : Prop := ∃ M : ℝ, ∀ x ∈ S, |x| ≤ M

-- Def 3.2.4: Limit point (accumulation point) of a set
def limit_point (x : ℝ) (A : Set ℝ) : Prop :=
  ∀ ε > 0, ∃ y ∈ A, y ≠ x ∧ |y - x| < ε

-- Def 3.2.6: Isolated point
def isolated_point (x : ℝ) (A : Set ℝ) : Prop :=
  x ∈ A ∧ ¬limit_point x A

-- Smoke tests
#check @is_compact
#check @is_open
#check @is_closed
#check @is_connected
#check @is_perfect
#check @dense
#check @bounded
#check @limit_point
#check @isolated_point

end Analysis101
