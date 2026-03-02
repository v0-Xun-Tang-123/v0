# Language Reference

*Valid as of v0 Phase 7 (19/19 theorems, 76 domain entries).*

## Language overview

v0 is a Pythonic front-end to Lean 4. It is not a new logic — it is a translation layer. Every v0 program compiles deterministically to Lean 4, and Lean is the sole verifier.

### Key differences from Lean 4

If you already know Lean, these are the main syntactic changes:

| Lean 4 | v0 | Notes |
|--------|-----|-------|
| `∧` | `and` | keyword, not Unicode |
| `∨` | `or` | keyword, not Unicode |
| `¬` | `not` | keyword, not Unicode |
| `→` (in propositions) | `=>` | implication |
| `↔` | `<=>` | bi-implication |
| `∀` | `forall` | keyword |
| `∃` | `exists` | keyword |
| `by\n  tactic` | indented proof block | Python-style indentation |
| `:= by\n  tactic` | `-> Prop:\n    tactic` | theorem syntax |
| `theorem name : P := by` | `theorem name -> P:` | one-line form |
| `rcases h with ⟨a, b⟩` | `cases h as (a, b):` | destructuring |
| `| inl hp =>` | `case inl(hp):` | branch syntax |

### Design constraints

For the full design philosophy, see [About v0](about.md). In brief: Lean is the sole verifier, each construct has one meaning, syntax is Pythonic, and domain libraries pin the API.

### Build modes

**Strict mode** (`--strict`): runs Lean verification and fails on any `sorry` (unfinished step). Use for final verification.

**Verify mode** (`--verify`): runs Lean verification but allows `sorry`. Use during proof development.

**Draft mode** (no flag): emits Lean without running verification.

Gap reports (`--gap-report`) require `--verify` or `--strict` — Lean must run to identify unfinished steps. The report includes goal type, local context, and solvability for each gap.

**Batch mode** (`python -m v0c.batch`): processes multiple v0 files in one invocation. Supports `--verify`, `--server` (persistent Lean process for faster verification), `--json` (machine-readable output), and `--threads N` (parallel parse+emit). Results are printed as a summary table or JSON.

### Construct summary

| Category | Constructs |
|----------|-----------|
| Structure | `assume`, `let`, `have`, `show`, `suffices`, `obtain` |
| Branching | `cases`, `by_cases` / `either`, `induction` |
| Application | `apply`, `exact`, `use`, `constructor` |
| Rewriting | `rewrite`, `calc` |
| Escape | `lean { }` — inline Lean tactic mode |

These are the v0 constructs. Inside `lean { }` blocks, any Lean tactic is available (`linarith`, `norm_num`, `ring`, `simp`, `omega`, `positivity`, `abs_lt`, `nlinarith`, etc.). The v0 construct list is intentionally small — expressiveness scales through domain libraries and the lean escape, not by adding keywords.

#### Pythonic aliases

Several constructs have aliases that read more naturally:

| Alias | Equivalent | Example |
|-------|-----------|---------|
| `either` | `by_cases` | `either hx : x > 0:` |
| `given` | `assume` | `given x : Real` |
| `split` | `constructor` | `split` |
| `enough` | `suffices` | `enough h : P:` |
| `implies` | `=>` | `P implies Q` |
| `iff` | `<=>` | `P iff Q` |

These map predictably to Lean patterns. The full catalog is in the Syntax Reference section below.

### Escape hatch overview

When the domain library doesn't cover something, a `lean { ... }` block passes raw Lean through. Errors inside the block map to the containing v0 step with a note that they're inside a Lean block. See the Lean Escape Hatch section below.

### Step IDs

Every proof step gets a stable ID. IDs are assigned automatically by the compiler but can be set explicitly with `@step_id` annotations. Step IDs are used for:
- Error messages ("error at step T7.3")
- Gap reports ("gap H12 at step T9.5")
- Agent planning ("solve gap at step T18.7")

## Syntax reference

This page catalogs every v0 construct. For worked examples, see the [tutorial](tutorial.md).

*All syntax below is implemented: the parser accepts it, the emitter produces Lean, and domain library names (e.g., `tends_to`, `abs_triangle`) are resolved via the Analysis101 manifest.*

### File structure

```
world <name>

module <dotted.name>

import <name>, <name>
from <module> import <name>, <name>

definition <name>(<params>) : <type> := <expr>

theorem <name>(<params>) -> <prop>:
    <proof steps>
```

#### world

Declares the domain library. At most one per file. By convention, appears before theorems. The name must match a domain library directory in the Lean workspace; the optional `as` alias sets the prefix used in proof code.

The canonical form for Analysis101:

```
world abbott.analysis as RA
```

Short form (name and prefix are the same):

```
world RA
```

The short form works for parsing and emission, but Lean verification requires the name to match the workspace directory structure (e.g. `abbott.analysis` maps to `V0/Analysis101/`).

#### module

Declares the Lean module name for the emitted file.

```
module MyProofs.Basic
```

#### import

Imports a module or specific names from a module. Must appear after `world`, before definitions and theorems.

```
import my_lemmas
from my_lemmas import useful_bound
```

### Declarations

#### definition

Defines a named mathematical object. Two forms:

Assignment form (`definition` keyword, `:=`):

```
definition square(n : Nat) : Nat := n * n
```

Block form (`def` keyword, `->`, proof body):

```
def double(n : Nat) -> Nat:
    exact n + n
```

#### theorem / lemma

States and proves a theorem. `lemma` is an alias for `theorem`. Two forms:

**One-line form** — parameters and return type on one line, proof body indented:

```
theorem identity(P : Prop, h : P) -> P:
    exact h
```

```
theorem implication(P : Prop, Q : Prop) -> P => Q => P:
    assume hp : P
    assume hq : Q
    exact hp
```

**Two-block form** — statement on its own indented block, then `proof:` block:

```
theorem my_result:
    forall x : Real, x > 0 => x + 1 > 1
proof:
    assume x
    assume hx : x > 0
    exact add_pos_of_pos(hx)
```

The one-line form requires parentheses even when there are no parameters: `theorem t() -> P:`. Omitting the parentheses (`theorem t -> P:`) is a parse error — use the two-block form instead for parameterless theorems. The two-block form is also preferred when the statement is long or uses quantifiers that benefit from a separate block.

### Proof constructs

#### assume

Introduces a hypothesis or variable. Can introduce multiple binders on one line.

```
assume x : Real
assume hx : x > 0
assume x                   # bare (type inferred)
assume hp : P, hq : Q     # multiple on one line
```

#### let

Introduces a local definition with a computed value.

```
let N = archimedean_N(eps)
let delta = min(1, eps / (2 * M))
```

#### have

Proves an intermediate fact. Three forms:

Block form — prove in an indented block:

```
have h : abs(x) < eps:
    <proof of this fact>
```

By form — prove with a one-line justification:

```
have h : abs(x) < eps by some_lemma(arg1, arg2)
```

Assign form — bind a term directly:

```
have h := RA.add_zero(a)
```

#### show

Restates the current goal for clarity. Two forms:

Block form — with an indented proof:

```
show abs(a - b) < eps:
    <proof>
```

Single-line form — just restates the goal for documentation. No semantic effect (unlike all other constructs above, which are load-bearing); the proof follows as subsequent steps:

```
show P
exact h
```

#### suffices

Reduces the goal: state a sufficient condition, then show the original goal follows from it.

:::{warning}
**Block ordering is reversed from natural reading.** The indented block under `suffices` proves the *conclusion* (assuming the sufficient condition holds). The steps *after* the block prove the sufficient condition itself. This is the opposite of "it suffices to show X" → "here is X" → "therefore the original goal."
:::

Named form — the block proves the conclusion using `h`, then the remaining steps prove `h`:

```
suffices h : abs(a - b) = 0:
    -- Block: prove original goal assuming h
    exact eq_of_abs_sub_eq_zero(h)
-- After block: prove the sufficient condition
exact abs_eq_zero_of_trivial
```

Anonymous form (no hypothesis name — refers to `this`):

```
suffices P:
    exact this
exact hp
```

#### apply

Apply a lemma or hypothesis to the current goal.

```
apply triangle_inequality
```

#### exact

Close the goal with an exact term.

```
exact h
exact add_halves(eps)
```

#### use

Provide a witness for an existential goal. The current goal must be `exists x, ...` — if the goal is not existential, `use` will fail with "unknown tactic" or a type mismatch. For non-existential goals, use `exact` or `apply` instead.

```
use N
```

#### constructor

Split a conjunction, biconditional (`<=>`), or other multi-constructor goal. Takes no arguments and no block — the remaining goals are solved by the following steps.

```
constructor
exact hp
exact hq
```

#### obtain

Extract a witness and proof from an existential hypothesis. Shorthand for destructuring `cases`.

```
obtain N, hN from h
obtain delta, hdelta_pos, hdelta from h_cont
```

No parentheses around the binder names. This is equivalent to `cases h as (N, hN):` but reads more naturally when you just need the components without further proof steps in the block.

#### cases

Eliminate a disjunction, existential, or inductive type. Two forms:

Destructuring form — binds names into the current context:

```
cases h as (hp, hq):
    exact hp
```

*(Verified example: `tests/corpus/snippets/verify_cases_destruct.v0`)*

Branch form — handles each case with a labeled branch:

```
cases h:
    case inl(hp):
        exact Or.inr(hp)
    case inr(hq):
        exact Or.inl(hq)
```

*(Verified example: `tests/corpus/snippets/verify_cases_branch.v0`)*

Existentials use `intro` as the branch name:

```
cases h:
    case intro(n, hn):
        use n
        exact hn
```

**Constructor name mapping.** Branch names in `cases` are Lean constructor names, not v0 keywords. The names come from Lean's internal representation of each type — `Or` is built from `inl` (inject left) and `inr` (inject right), `And` and `Exists` are built from `intro`. The compiler passes these through unchanged. Common mappings:

| v0 type | Lean type | Branch names | Bindings |
|---------|-----------|-------------|----------|
| `P and Q` | `And` | `intro(hp, hq)` | both conjuncts |
| `P or Q` | `Or` | `inl(hp)`, `inr(hq)` | left/right disjunct |
| `exists x, P x` | `Exists` | `intro(x, hx)` | witness + proof |
| `Nat` | `Nat` | `zero`, `succ(n)` | predecessor |
| `Bool` | `Bool` | `true`, `false` | (none) |

To find the correct branch names for other types, check the Lean constructor names (e.g., `#check @Or.inl` in Lean).

**Theorem naming.** Avoid names that collide with Lean or Mathlib declarations. Common conflicts: `or_comm`, `and_comm`, `not_not`. Add a suffix like `_v0` or use a more specific name.

#### by_cases / either

Classical case split on a decidable proposition. `either` is an alias for `by_cases`.

With else:

```
by_cases hx : x > 0:
    <proof when x > 0>
else:
    <proof when not x > 0>
```

Without else (when only the positive case needs proof):

```
by_cases hp : P:
    exact hp
```

#### induction

Induction on a natural number or inductive type.

```
induction n:
    case zero:
        <proof>
    case succ(n, ih):
        <proof>
```

#### rewrite

Rewrite the goal using an equality.

```
rewrite h
rewrite [h1, h2]
```

Target a specific hypothesis instead of the goal:

```
rewrite h at goal
```

Note: `goal` here is parsed as a name, not a reserved keyword. It refers to rewriting in the goal (the default target). To rewrite in a hypothesis, use `rewrite h at hyp_name`.

#### calc

Chain of equalities or inequalities with justifications. Two forms:

Inline form — initial expression on the `calc` line:

```
calc abs(a - b)
    <= abs(a - c) + abs(c - b)   by abs_triangle
    < eps/2 + eps/2              by h1, h2
    = eps                        by add_halves
```

Block form — initial expression on the next line, subsequent steps use `_` as a placeholder for the left-hand side:

```
calc:
    a + b + c
    = b + a + c by rewrite RA.add_comm(a, b)
    _ = c + (b + a) by rewrite RA.add_comm_assoc
    _ = c + b + a by rewrite RA.add_assoc(c, b, a)
```

### Justifications

The `by` keyword in `have` and `calc` steps accepts these forms:

```
have h : P by exact lemma_name       # explicit tactic
have h : P by apply lemma_name       # apply a lemma
have h : P by rewrite h              # rewrite
have h : P by lemma_name(arg)        # bare expression (shorthand for exact)
have h : P by apply f; exact a; exact b   # semicolon-chained steps
```

### Propositions and connectives

v0 uses English keywords for logical connectives. If you know Lean, note the differences:

| v0 syntax | Lean equivalent | Meaning |
|-----------|----------------|---------|
| `P and Q` | `P ∧ Q` | conjunction |
| `P or Q` | `P ∨ Q` | disjunction |
| `not P` | `¬P` | negation |
| `P => Q` | `P → Q` | implication |
| `P <=> Q` | `P ↔ Q` | bi-implication (iff) |
| `forall x : T, P` | `∀ x : T, P` | universal quantifier |
| `exists x : T, P` | `∃ x : T, P` | existential quantifier |

Types used in parameters:

| v0 type | Description |
|---------|-------------|
| `Prop` | propositions |
| `Nat` | natural numbers |
| `Real` | real numbers (requires Mathlib) |
| `P -> Q` | function type (in parameter position) |

**`->` vs `=>`:** In parameter types, `->` means function type (`h : P -> Q`). In propositions, `=>` means implication (`P => Q`). Both compile to Lean's `→`. Use `->` in type annotations and `=>` in the theorem statement.

### Expressions

Expressions appear in `exact`, `apply`, `use`, `let`, `have :=`, and `calc` steps.

```
x                          # name reference
42                         # number literal
f(x, y)                   # function call
x.field                   # field access
x + y, x - y, x * y, x / y   # arithmetic
-x                         # negation
fun x => x + 1            # anonymous function (fat arrow)
lambda n : f(n)           # lambda (colon syntax, alternative)
(x : Real)                # type ascription
this                       # refers to the most recent anonymous result
```

### Special constructs

#### lean block

Pass raw Lean through when the domain library doesn't cover something.

```
lean { exact Real.add_lt_add (h1 N (le_max_left N1 N2)) (h2 N (le_max_right N1 N2)) }
```

See the Lean Escape Hatch section below.

#### Gaps (draft mode)

Explicit gaps for unfinished proof steps.

Gap form — with a step label and optional description:

```
gap @my_gap_id "description of what's missing"
```

Hole form — with a name and optional description:

```
hole H: "need proof of P"
```

#### Step labels

Optional explicit step ID annotation. Can be added to any proof step.

```
have h : P by lemma_name @step_7
exact h @step_8
```

## Lean escape hatch

The domain library covers a curated set of definitions and lemmas. When you need something outside that set, the `lean` block passes raw Lean 4 code through the compiler without translation.

### Syntax

Brace form (the only form currently supported):

```
lean { exact Real.add_lt_add (h1 N (le_max_left N1 N2)) (h2 N (le_max_right N1 N2)) }
```

### How it works

1. The parser treats the contents as opaque text — no v0 parsing happens inside
2. The emitter copies the Lean code verbatim into the output `.lean` file
3. Lean verifies it like any other code
4. Errors inside the block map to the containing v0 step with the note "(inside lean block)"

### When to use it

- A Mathlib lemma you need isn't in the domain library
- A proof step requires a Lean idiom that v0 doesn't have a construct for
- You're debugging and want to try raw Lean to isolate a problem

### When not to use it

- If the domain library has what you need, use v0 constructs instead
- If you find yourself using `lean` blocks frequently, that signals the domain library needs expansion

### Error handling

Errors inside `lean` blocks are reported at the v0 level but include the original Lean error:

```
error at step T9.5 (inside lean block):
    type mismatch: expected Real, got Nat
    Lean line 47: exact Nat.succ n
```

The source map points to the `lean` block in your v0 file, not to specific lines within the block.

For the full design rationale, see [About v0](about.md).
