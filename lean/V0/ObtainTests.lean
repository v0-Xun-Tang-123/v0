/-
  Obtain tactic behavior tests for v0 desugaring decisions.
  All tests use core Lean 4 only (no Mathlib).
-/

-- Test 1: Simple existential
example (h : ∃ x : Nat, x > 0) : True := by
  obtain ⟨x, hx⟩ := h
  trivial

-- Test 2: Nested existential
example (h : ∃ x : Nat, ∃ y : Nat, x + y = 5) : True := by
  obtain ⟨x, y, hxy⟩ := h
  trivial

-- Test 3: Existential + conjunction
example (h : ∃ x : Nat, x > 0 ∧ x < 10) : True := by
  obtain ⟨x, hpos, hlt⟩ := h
  trivial

-- Test 4: From applied lemma (not just hypothesis)
example : (∃ x : Nat, x = 0) → True := by
  intro h
  obtain ⟨x, hx⟩ := h
  trivial

-- Test 5: With explicit type annotation
example (h : ∃ x : Nat, x > 0) : True := by
  obtain ⟨x : Nat, hx : x > 0⟩ := h
  trivial

-- Comparison: same 5 tests with rcases

-- rcases Test 1: Simple existential
example (h : ∃ x : Nat, x > 0) : True := by
  rcases h with ⟨x, hx⟩
  trivial

-- rcases Test 2: Nested existential
example (h : ∃ x : Nat, ∃ y : Nat, x + y = 5) : True := by
  rcases h with ⟨x, y, hxy⟩
  trivial

-- rcases Test 3: Existential + conjunction
example (h : ∃ x : Nat, x > 0 ∧ x < 10) : True := by
  rcases h with ⟨x, hpos, hlt⟩
  trivial

-- rcases Test 4: From hypothesis
example : (∃ x : Nat, x = 0) → True := by
  intro h
  rcases h with ⟨x, hx⟩
  trivial

-- rcases Test 5: With explicit type
example (h : ∃ x : Nat, x > 0) : True := by
  rcases h with ⟨x : Nat, hx : x > 0⟩
  trivial

-- Bad pattern test: wrong arity (should fail)
-- Uncomment to see error:
-- example (h : ∃ x : Nat, x > 0) : True := by
--   obtain ⟨x, hx, extra⟩ := h
--   trivial
