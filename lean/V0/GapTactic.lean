import Lean

/-!
# v0_gap tactic — goal and context extraction at sorry sites

Accepts a step ID string, logs the goal type and local context
as structured output parseable by the gap reporter.
-/

open Lean Elab Tactic Meta in
/-- Extract goal + context at a sorry site. Leaves the goal unchanged. -/
elab "v0_gap" stepId:str : tactic => do
  let goal ← getMainGoal
  let goalType ← goal.getType
  let goalFmt ← ppExpr goalType
  let lctx ← getLCtx
  let mut ctxEntries : Array String := #[]
  for decl in lctx do
    unless decl.isImplementationDetail do
      let typeFmt ← ppExpr decl.type
      ctxEntries := ctxEntries.push s!"{decl.userName} : {typeFmt}"
  let stepStr := stepId.getString
  -- Use ||| as separator — commas appear in Lean types like ∀ (x : Nat), P x
  let ctxStr := String.intercalate "|||" ctxEntries.toList
  logInfo s!"v0_gap_v3|{stepStr}|{goalFmt}|[{ctxStr}]"

-- Validation: use the tactic in a proof.
theorem gap_toolchain_test (P : Prop) (h : P) : P := by
  v0_gap "test.1"
  exact h
