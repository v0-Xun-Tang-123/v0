# Limitations

v0 is a thin translation layer. It does not extend Lean's logic or Mathlib's library. This page lists what v0 cannot express, what it does not attempt, and where the boundaries are.

## What v0 cannot express

**No tactic scripting.** v0 has no looping, branching on goal state, or custom tactic combinators. Each proof step is a fixed instruction. If a proof requires a tactic macro or `repeat`, use a `lean { }` escape block.

**No metaprogramming.** v0 does not expose Lean's `MetaM`, `TacticM`, or macro system. You cannot define custom tactics, elaborators, or syntax extensions in v0.

**No dependent pattern matching.** v0's `cases` construct handles simple destructuring and branches. Lean's full dependent pattern matching (nested `match`, dot patterns, discriminant refinement) is not available — use `lean { }` for these.

**No type classes or instances.** v0 does not declare type class instances. The domain library provides pre-wired instances through Mathlib imports. If you need a new instance, define it in a Lean file and import it.

**No universe polymorphism.** All v0 types live in a fixed universe. Lean's `Sort u`, `Type u`, and universe level arithmetic are not exposed.

**No notation declarations.** v0's notation is fixed by the parser. You cannot add new operators or change precedence.

**One world per file.** Each v0 file may declare at most one `world`. Multi-domain proofs that mix domain libraries (e.g. analysis and algebra) require separate files with cross-file imports. This mirrors Lean's convention of one namespace focus per file.

## Domain library boundaries

Each domain library covers a specific scope. Analysis101 covers undergraduate real analysis from Abbott's *Understanding Analysis*. It does not cover:

- Measure theory or Lebesgue integration
- Complex analysis
- Multivariable calculus
- Topology beyond metric spaces
- Abstract algebra

When a proof step requires a concept outside the domain library, use a `lean { }` block or add the concept to the manifest.

## What v0 does not attempt

**No proof search.** v0 does not search for proofs. Every step must be explicit. This is by design — proof search obscures the argument structure that makes proofs readable.

**No AI integration.** v0 does not call LLMs or external solvers. It compiles what you write and reports what Lean says. The "AI-friendly" design means v0 proofs are easy for LLMs to *read and write* — not that v0 uses AI internally.

**No partial verification.** A proof either passes strict Lean verification or it doesn't. Draft mode tracks gaps explicitly, but there is no "mostly correct" state. (Gap reports show what remains to prove — see [Error Catalog](errors.md#gap-reports).)

## Domain feasibility

Not every mathematical domain can be covered by a v0 domain library today. The constraints:

| Limitation | Blocks |
|-----------|--------|
| No type classes or instances | Domains needing custom instances (e.g. new algebraic structures) |
| No dependent pattern matching | Domains with inductive families (e.g. syntax trees, well-founded recursion) |
| No universe polymorphism | Category theory, higher-order abstract nonsense |
| No notation declarations | Domains needing custom operators |
| No tactic scripting | Domains where `repeat`/`simp` loops are standard proof style |

A domain is feasible if its proofs can be written with v0's fixed tactic set plus `lean { }` escapes for the gaps. Analysis101 is feasible because real analysis proofs are mostly `assume`/`have`/`show`/`obtain` with occasional `linarith` escapes. A domain like category theory — where proofs routinely compose morphisms via custom notation and require `simp` loops — would need significant escape hatch usage, reducing v0's value.

## Escape hatch

The `lean { }` block exists precisely for these boundaries. When v0 syntax doesn't cover what you need, drop to raw Lean. Errors inside the block map back to the containing v0 step.

The goal is for escape hatch usage to decrease as domain libraries grow. Currently 14 of 21 canonical proofs use only v0 syntax; the other 7 use escapes for inequality reasoning (`linarith`, `norm_num`, `abs_lt`). See the [escape hatch section](language-reference.md#lean-escape-hatch) in the Language Reference for syntax and error handling details.
