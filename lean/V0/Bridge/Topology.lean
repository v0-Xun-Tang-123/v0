import V0.Analysis101.Topology
import Mathlib.Topology.Order.IntermediateValue

/-!
# Bridge: Topology ↔ Mathlib
Abbott: Theorem 3.3.4 (Heine-Borel), Def 3.2.4-6, Thm 3.4.6
Manifest entries: is_compact, bounded, limit_point, isolated_point, connected_iff_interval
-/

namespace Analysis101

theorem is_compact_iff_IsCompact {S : Set ℝ} :
    is_compact S ↔ IsCompact S := by
  simpa [is_compact] using (Metric.isCompact_iff_isClosed_bounded (s := S)).symm

/-- Abbott Def 3.2.5: A set is bounded iff it is metrically bounded. -/
theorem bounded_iff_isBounded {S : Set ℝ} :
    bounded S ↔ Bornology.IsBounded S := by
  constructor
  · rintro ⟨M, hM⟩
    rw [Metric.isBounded_iff]
    refine ⟨2 * M, fun {x} hx {y} hy => ?_⟩
    rw [Real.dist_eq]
    have h1 := dist_triangle x 0 y
    simp only [Real.dist_eq, sub_zero, zero_sub, abs_neg] at h1
    linarith [hM x hx, hM y hy]
  · intro h
    rw [Metric.isBounded_iff] at h
    rcases S.eq_empty_or_nonempty with rfl | ⟨a, ha⟩
    · exact ⟨0, fun _ hx => by simp at hx⟩
    · obtain ⟨C, hC⟩ := h
      refine ⟨C + |a|, fun y hy => ?_⟩
      have hd := hC hy ha
      rw [Real.dist_eq] at hd
      linarith [abs_sub_abs_le_abs_sub y a]

/-- Abbott Def 3.2.4: limit point ↔ membership in closure of punctured set. -/
theorem limit_point_iff_mem_closure_diff {x : ℝ} {A : Set ℝ} :
    limit_point x A ↔ x ∈ closure (A \ {x}) := by
  simp only [limit_point, Metric.mem_closure_iff, Set.mem_diff, Set.mem_singleton_iff]
  constructor
  · intro h ε hε
    obtain ⟨y, hy, hne, hlt⟩ := h ε hε
    exact ⟨y, ⟨hy, hne⟩, by rwa [Real.dist_eq, abs_sub_comm]⟩
  · intro h ε hε
    obtain ⟨y, ⟨hy, hne⟩, hlt⟩ := h ε hε
    exact ⟨y, hy, hne, by rwa [← abs_sub_comm, ← Real.dist_eq]⟩

/-- Abbott Def 3.2.6: isolated point ↔ member not in closure of punctured set. -/
theorem isolated_point_iff {x : ℝ} {A : Set ℝ} :
    isolated_point x A ↔ x ∈ A ∧ x ∉ closure (A \ {x}) := by
  simp [isolated_point, limit_point_iff_mem_closure_diff]

/-- Abbott Thm 3.4.6: Connected subsets of ℝ are exactly the intervals. -/
theorem connected_iff_interval {S : Set ℝ} :
    IsPreconnected S ↔ Set.OrdConnected S :=
  isPreconnected_iff_ordConnected

-- Smoke tests
#check @is_compact_iff_IsCompact
#check @bounded_iff_isBounded
#check @limit_point_iff_mem_closure_diff
#check @isolated_point_iff
#check @connected_iff_interval

end Analysis101
