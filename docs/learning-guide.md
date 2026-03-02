# Learning Guide

This guide tells you exactly what to read, in what order, to learn v0 and write verified proofs. Follow it sequentially.

## If you are an agent

v0 files use the `.v0` extension. Compile with `python -m v0c compile file.v0 -o output.lean --strict`. Draft mode (`--verify --gap-report`) produces a JSON gap report with goal types, local context, and source locations for each unfinished step — use `python -m v0c compile file.v0 --verify --gap-report --json-errors` for machine-readable output. The [Error Catalog](errors.md) documents every error category and the gap report JSON schema.

## Prerequisites

You should already know:
- Basic logic (propositions, implications, conjunction, disjunction, quantifiers)
- What a proof assistant does (optional: familiarity with Lean 4)

## Available lemmas

v0 proofs can reference any Lean 4 or Mathlib name directly. Common ones used in the verified examples:

- `Or.inl`, `Or.inr` — inject into a disjunction
- `And.intro` — introduce a conjunction
- `rfl` — reflexivity of equality
- `congrArg` — congruence (if `a = b` then `f a = f b`)
- `Nat.zero`, `Nat.succ` — natural number constructors
- `Nat.add_comm`, `Nat.add_assoc` — arithmetic properties

When a domain library is active (`world RA`), additional names from the library become available. See [Library Reference](library-reference.md).

## Reading order

### 1. What v0 is (2 min)

**Read:** [About v0](about.md)

After reading, you should know:
- v0 is a Pythonic front-end that compiles to Lean 4
- Lean is the sole verifier — v0 adds no axioms
- Domain libraries pin definitions and lemma names
- Draft mode produces structured gap reports

### 2. Syntax overview (5 min)

**Read:** [Language Reference](language-reference.md) — sections "Key differences from Lean 4" and "Construct summary"

After reading, you should know:
- v0 uses `and`/`or`/`not`/`=>`/`<=>` instead of Lean's Unicode symbols
- Blocks use `:` + indentation (Python-style)
- The main proof constructs: `assume`, `exact`, `apply`, `have`, `cases`, `constructor`, `calc`

### 3. Write simple proofs (10 min)

**Read:** [Tutorial](tutorial.md) — "Your first proof" section (Steps 1-6)

**Then read these verified example files** (in this order):

| File | What it teaches |
|------|----------------|
| `tests/corpus/snippets/verify_identity.v0` | `exact` |
| `tests/corpus/snippets/verify_implication.v0` | `assume` + `exact` |
| `tests/corpus/snippets/verify_apply_chain.v0` | `apply` + `exact` |
| `tests/corpus/snippets/verify_conjunction.v0` | `constructor` |
| `tests/corpus/snippets/verify_have_block.v0` | `have` block |
| `tests/corpus/snippets/verify_cases_destruct.v0` | `cases` destructuring |
| `tests/corpus/snippets/verify_cases_branch.v0` | `cases` with branches |

After this, you should be able to write proofs using `exact`, `apply`, `assume`, `have`, `constructor`, and `cases`.

### 4. Full syntax reference (10 min)

**Read:** [Language Reference](language-reference.md) — full "Syntax reference" section

Pay special attention to:
- **Constructor name mapping table** (in the `cases` section) — branch names are Lean constructor names (`inl`/`inr` for `Or`, `intro` for `And`/`Exists`)
- **`->` vs `=>`** — `->` is function type in parameter position, `=>` is implication in propositions
- **Theorem naming** — avoid names that collide with Lean builtins (`or_comm`, `and_comm`, `not_not`)

### 5. More verified examples (5 min)

**Read these additional files** for constructs beyond the basics:

| File | What it teaches |
|------|----------------|
| `tests/corpus/snippets/verify_have_by.v0` | `have` with inline `by` |
| `tests/corpus/snippets/verify_have_assign.v0` | `have` with `:=` |
| `tests/corpus/snippets/verify_let.v0` | `let` binding |
| `tests/corpus/snippets/verify_show.v0` | `show` block |
| `tests/corpus/snippets/verify_show_single.v0` | `show` single-line form |
| `tests/corpus/snippets/verify_suffices_named.v0` | `suffices` with named hypothesis |
| `tests/corpus/snippets/verify_suffices_anon.v0` | `suffices` anonymous (uses `this`) |
| `tests/corpus/snippets/verify_by_cases.v0` | `by_cases` with else |
| `tests/corpus/snippets/verify_by_cases_only.v0` | `by_cases` without else |
| `tests/corpus/snippets/verify_rewrite.v0` | `rewrite` |
| `tests/corpus/snippets/verify_rewrite_chain.v0` | multiple sequential rewrites |
| `tests/corpus/snippets/verify_calc.v0` | `calc` chain |
| `tests/corpus/snippets/verify_induction.v0` | `induction` |
| `tests/corpus/snippets/verify_iff_prop.v0` | `<=>` introduction |
| `tests/corpus/snippets/verify_not_prop.v0` | `not` introduction |
| `tests/corpus/snippets/verify_forall_prop.v0` | `forall` instantiation |
| `tests/corpus/snippets/verify_def.v0` | `def` keyword |
| `tests/corpus/snippets/verify_lean_escape.v0` | `lean { }` escape hatch |

### 5b. Advanced patterns (5 min)

**Read these files** for nested and composed proof structures:

| File | What it teaches |
|------|----------------|
| `tests/corpus/snippets/verify_nested_have.v0` | nested intermediate facts |
| `tests/corpus/snippets/verify_suffices_nested.v0` | nested `suffices` |
| `tests/corpus/snippets/verify_cases_nested.v0` | nested case analysis |
| `tests/corpus/snippets/verify_have_in_branch.v0` | `have` inside case branches |
| `tests/corpus/snippets/verify_show_after_cases.v0` | `show` after destructuring |

### 6. Lean escape hatch (2 min)

**Read:** [Language Reference](language-reference.md) — "Lean escape hatch" section

When v0 constructs aren't enough, `lean { }` passes raw Lean through. Use it sparingly.

### 7. Error messages (3 min)

**Read:** [Error Catalog](errors.md)

After reading, you should know:
- The 8 error categories and what each means
- How to read the solvability level (`local_syntax`, `local_semantic`, `strategy`)
- How to get machine-readable errors with `--json-errors`

### 8. Compiler internals (optional, 5 min)

**Read:** [Compiler Internals](internals.md) — "Compiler pipeline" and "Gap reports" sections

Only needed if you want to understand how v0 compiles to Lean or how gap reports work.

## Quick reference card

```
# Theorem (one-line form)
theorem name(params) -> Prop:
    proof steps

# Theorem (two-block form)
theorem name:
    proposition
proof:
    proof steps

# Close goal with exact term
exact h

# Apply a function/lemma to change the goal
apply f

# Introduce a hypothesis
assume h : P

# Prove an intermediate fact
have h : P:
    proof of P

# Local definition
let x = expr

# Split conjunction goal
constructor

# Extract witness from existential (preferred for ∃)
obtain w, hw from h

# Destructure conjunction (preferred for ∧)
cases h as (a, b):
    proof using a, b

# Branch on disjunction (use Lean constructor names)
cases h:
    case inl(hp):
        proof for left
    case inr(hq):
        proof for right

# Rewrite
rewrite h

# Calc chain
calc expr
    = expr2    by justification
    < expr3    by justification

# Escape to raw Lean
lean { exact some_lean_tactic }
```

## Proof patterns by goal shape

When you see a goal, use this table to pick the right construct.

| Your goal looks like | Strategy | v0 construct | Example |
|---------------------|----------|-------------|---------|
| `P` (and you have `h : P`) | Close directly | `exact h` | |
| `P` (and you have `h : Q -> P`, `hq : Q`) | Apply the function | `apply h` then `exact hq` | |
| `P => Q` | Assume the antecedent | `assume h : P` then prove `Q` | |
| `A and B` | Prove both sides | `constructor` then prove `A`, prove `B` | |
| `A or B` (prove left) | Inject left | `exact Or.inl h` or `lean { exact Or.inl h }` | |
| `A or B` (prove right) | Inject right | `exact Or.inr h` or `lean { exact Or.inr h }` | |
| `not A` (i.e., `A -> False`) | Assume `A`, derive contradiction | `assume h : A` then derive `False` | |
| `A <=> B` | Prove both directions | `constructor` then prove `A => B`, prove `B => A` | |
| `forall x, P x` | Introduce the variable | `assume x : T` then prove `P x` | |
| `exists x, P x` | Provide a witness | `use witness` then prove `P witness` | |
| Something equals something | Rewrite or calc | `rewrite h` or `calc` chain | |
| Anything (from `h : A or B`) | Case split | `cases h:` with `case inl`/`case inr` branches | |
| Anything (from `h : A and B`) | Destructure | `cases h as (ha, hb):` | |
| Anything (from `h : Exists ...`) | Extract witness | `obtain w, hw from h` | |
| Anything (about Nat) | Induction | `induction n:` with `case zero`/`case succ` | |

**`obtain` vs `cases`:** Use `obtain w, hw from h` for existentials — it mirrors "let w be such that..." in textbook proofs. Use `cases h as (a, b):` for conjunctions. Both work for either, but this convention matches how mathematicians write.

**When stuck:** check what hypotheses you have, then check this table for the goal shape. If no construct fits, use `lean { }` as an escape hatch.

## Pre-compile checklist

Before running the compiler, check:

- [ ] **Constructor names are Lean-native:** `inl`/`inr` (Or), `intro` (And/Exists), `zero`/`succ` (Nat), `true`/`false` (Bool)
- [ ] **`->` vs `=>`:** Inside `(name : ...)` parameter types? Use `->`. After the last `)` or `:` in a proposition? Use `=>`
- [ ] **Colons after block headers:** `have h : P:` and `cases h:` need the trailing `:`
- [ ] **Indentation is consistent:** blocks are indented under their headers
- [ ] **Theorem name doesn't collide:** avoid `or_comm`, `and_comm`, `not_not`, etc.

## Debugging example

Here is a proof with a deliberate error and how to fix it:

```
-- BROKEN: uses wrong branch name
theorem or_swap(P : Prop, Q : Prop, h : P or Q) -> Q or P:
    cases h:
        case left(hp):
            exact Or.inr hp
        case right(hq):
            exact Or.inl hq
```

The compiler will report a parse error — `left` and `right` are not valid branch names. v0 uses Lean's constructor names. For `Or`, the constructors are `inl` and `inr`:

```
-- FIXED: uses correct Lean constructor names
theorem or_swap(P : Prop, Q : Prop, h : P or Q) -> Q or P:
    cases h:
        case inl(hp):
            exact Or.inr hp
        case inr(hq):
            exact Or.inl hq
```

**Recovery rule:** when a branch name fails, check the constructor name mapping table in the language reference.

## Common mistakes

1. **Using `∧`/`∨`/`¬`/`→` instead of `and`/`or`/`not`/`=>`** — v0 uses English keywords
2. **Using `case left`/`case right` for Or** — use `case inl`/`case inr` (Lean constructor names)
3. **Naming a theorem `or_comm`** — conflicts with Lean builtin; use `or_comm_v0` or similar
4. **Forgetting the colon after block headers** — `have h : P:` needs the trailing `:`
5. **Mixing up `->` and `=>`** — inside `(name : ...)`? Use `->`. After the last `)` or `:` in a proposition? Use `=>`

## Tactic chooser

Which v0 construct or Lean tactic closes this goal?

| Goal shape | v0 construct | Example |
|---|---|---|
| `a = b` where both sides simplify | `by simp` or `by ring` or `by norm_num` | `have h: 2 + 3 = 5 by norm_num` |
| `a = b` where both sides are definitionally equal | `by trivial` | `have h: 0 + n = n by trivial` |
| `a ≤ b` or `a < b` (linear arithmetic) | `by linarith` or `by omega` | `linarith` (standalone) |
| Polynomial identity | `by ring` | `have h: (a + b)^2 = a^2 + 2*a*b + b^2 by ring` |
| Numeric computation | `by norm_num` | `have h: (7 : Nat) > 3 by norm_num` |
| Decidable proposition | `by decide` | `have h: 3 ∈ [1,2,3] by decide` |
| Contradiction in hypotheses | `by contradiction` | `contradiction` (standalone) |
| Propositional logic | `by tauto` | `tauto` (standalone) |
| Provide witness for existential | `use expr` | `use 42` for `∃ n, P n` |
| Case split on decidable prop | `either name: P` | Two branches: `P` true and `P` false |
| Don't know — let Lean search | `by exact?` or `by apply?` | `exact?` (standalone) |

Tactics can appear standalone (as a proof step) or inline (after `by` in a `have` or `calc` step). When nothing works, use `hole` to mark the gap and move on — the gap report will show what Lean expects.
