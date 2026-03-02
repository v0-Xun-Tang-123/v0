# Tutorial

This tutorial covers installation and first proofs. By the end you will have compiled a v0 file, seen Lean verify it, and understood six core proof constructs.

**What you need to know:** No v0 experience. Basic logic (propositions, implications) helps. The worked examples use real analysis, but you can follow the proof structure without analysis background.

**Fastest path:** Docker (Option 1 below). Everything runs in a container — nothing installed on your host.

For the full syntax catalog, see the [Language Reference](language-reference.md).

## Installation

v0 requires Python 3.9+ and Lean 4.

### Prerequisites

- [Git](https://git-scm.com/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (for the recommended devcontainer path)

### Clone the repo

```bash
git clone <repository-url>
cd v0
```

### Option 1: Docker devcontainer (recommended)

Everything (Python, Lean, dependencies) runs inside a container. Nothing is installed on your host.

```bash
# Build the image (once)
docker build -t v0c-dev -f .devcontainer/Dockerfile .

# Start the container
./scripts/devcontainer-start.sh

# Run commands inside the container
docker exec v0c-dev make test
docker exec v0c-dev make lint
```

VS Code users can also open the repo and choose "Reopen in Container".

### Option 2: Manual setup

#### Install Lean 4

Install [elan](https://github.com/leanprover/elan) (the Lean version manager):

```bash
curl https://elan.lean-lang.org/elan-init.sh -sSf | sh
source ~/.elan/env
```

Verify:

```bash
lean --version    # should show Lean 4.x
lake --version    # should show Lake 5.x
```

#### Install v0

```bash
pip install -e ".[dev]"
```

#### Verify

```bash
make test           # run all tests
make lint           # check linting and formatting
make typecheck      # check types
```

### Build the docs

```bash
pip install -e ".[docs]"
make docs-serve     # build and serve at http://localhost:8000
```

## Your first proof

v0 proofs use core Lean propositions (no domain library needed). This section walks through increasingly complex proofs.

### Step 1: Identity — `exact`

The simplest proof: given P, prove P.

```
theorem identity(P : Prop, h : P) -> P:
    exact h
```

Save this as `my_proof.v0` inside the cloned repo directory (the Docker container mounts this directory). Then compile:

```bash
# If installed locally (Option 2):
python -m v0c compile my_proof.v0 -o /tmp/my_proof.lean --strict

# If using Docker (Option 1 — ensure the container is running via ./scripts/devcontainer-start.sh):
docker exec v0c-dev python -m v0c compile my_proof.v0 -o /tmp/my_proof.lean --strict
```

`--strict` runs Lean verification and fails on any `sorry` (unfinished step). If it passes, the proof is complete and correct. Use `--verify` instead of `--strict` to run Lean but allow `sorry` — useful during proof development. Omit both to emit Lean without verifying.

*(See `tests/corpus/snippets/verify_identity.v0`)*

**Notation:** `->` is function type (in parameter position); `=>` is implication (in proposition position). Both compile to Lean's `→`. See [Language Reference — Key differences](language-reference.md#key-differences-from-lean-4) for the full mapping.

### Step 2: Implication — `assume`, `exact`

Prove P implies P:

```
theorem implication(P : Prop) -> P => P:
    assume hp : P
    exact hp
```

`assume` introduces a hypothesis. `=>` is v0's implication operator (Lean's `→`).

*(See `tests/corpus/snippets/verify_implication.v0`)*

### Step 3: Modus ponens — `apply`, `exact`

Given P → Q and P, prove Q:

```
theorem modus_ponens(P : Prop, Q : Prop, h : P -> Q, hp : P) -> Q:
    apply h
    exact hp
```

`apply h` changes the goal from Q to P (since h : P → Q). Then `exact hp` closes it.

*(See `tests/corpus/snippets/verify_apply_chain.v0`)*

### Step 4: Conjunction — `constructor`

Prove P ∧ Q from P and Q:

```
theorem and_intro(P : Prop, Q : Prop, hp : P, hq : Q) -> P and Q:
    constructor
    exact hp
    exact hq
```

`constructor` splits the `and` goal into two subgoals. v0 uses `and` (not `∧`).

*(See `tests/corpus/snippets/verify_conjunction.v0`)*

### Step 5: Intermediate facts — `have`

Prove Q from P → Q and P, using an intermediate step:

```
theorem have_block(P : Prop, Q : Prop, h : P -> Q, hp : P) -> Q:
    have hq : Q:
        apply h
        exact hp
    exact hq
```

`have hq : Q:` proves Q in an indented block, then `hq` is available afterward.

*(See `tests/corpus/snippets/verify_have_block.v0`)*

### Step 6: Case analysis — `cases`

Eliminate a conjunction (and-elimination):

```
theorem and_elim_left(P : Prop, Q : Prop, h : P and Q) -> P:
    cases h as (hp, hq):
        exact hp
```

For disjunctions, use branch form. **Important:** branch names are Lean's constructor names — `inl`/`inr` for `Or`, `intro` for `And`/`Exists`. Using `left`/`right` will fail:

```
theorem or_comm_v0(P : Prop, Q : Prop, h : P or Q) -> Q or P:
    cases h:
        case inl(hp):
            exact Or.inr(hp)
        case inr(hq):
            exact Or.inl(hq)
```

*(See `verify_cases_destruct.v0` and `verify_cases_branch.v0`)*

### Compiling

To compile any `.v0` file:

```bash
# If installed locally:
python -m v0c compile path/to/file.v0 -o /tmp/output.lean --strict

# If using Docker:
docker exec v0c-dev python -m v0c compile path/to/file.v0 -o /tmp/output.lean --strict
```

The compiler:
1. Parses the v0 file into an AST
2. Translates the AST to Lean 4
3. Runs Lean to check correctness
4. Maps any errors back to your v0 proof steps

If something fails, you get an error pointing to the exact v0 step — not a raw Lean message.

### What errors look like

**Type mismatch** — you provided a term of the wrong type:

```
theorem wrong(P : Prop, Q : Prop, h : P) -> Q:
    exact h
```

The compiler reports:

```
Lean verification failed (exit 1, 1 errors):
  Type mismatch: h has type P but is expected to have type Q
```

**Fix:** You have `h : P` but the goal is `Q`. You need a function `P -> Q` or a different hypothesis.

**Wrong branch name** — you used `left`/`right` instead of Lean constructor names:

```
cases h:
    case left(hp):    -- wrong: should be inl
        ...
```

**Fix:** Use Lean constructor names: `inl`/`inr` for `Or`, `intro` for `And`/`Exists`. See the constructor name mapping table in the [Language Reference](language-reference.md).

### What a real analysis proof will look like

> **These examples show planned syntax that does not yet compile.** The `proof:` keyword, bare domain names (without `RA.` prefix), and some lemma names shown here are aspirational — they illustrate the intended reading experience but are not accepted by the current compiler. For proofs that compile end-to-end, see the worked examples below and the [Value Evidence](value-evidence.md) chapter pages.

Every v0 file will start with a `world` declaration that selects a domain library, then contain theorems with proofs:

```
# ASPIRATIONAL — does not compile in current v0
world RA

theorem seq_limit_unique:
    forall u : Nat -> Real, a b : Real,
    tends_to(u, a) => tends_to(u, b) => a = b
proof:
    assume u, a, b
    assume ha : tends_to(u, a)
    assume hb : tends_to(u, b)
    suffices abs(a - b) = 0:
        exact eq_of_abs_sub_eq_zero(this)
    apply abs_eq_zero_of_forall_eps
    assume heps : eps > 0
    have h1 : exists N1, forall n >= N1, abs(u(n) - a) < eps/2
        by tends_to_to_epsN(ha, eps/2)
    have h2 : exists N2, forall n >= N2, abs(u(n) - b) < eps/2
        by tends_to_to_epsN(hb, eps/2)
    let N = max(N1, N2)
    calc abs(a - b)
        <= abs(a - u(N)) + abs(u(N) - b)   by abs_triangle
        < eps/2 + eps/2                     by h1(N), h2(N)
        = eps                               by add_halves
```

## Worked examples

The proofs above use core Lean propositions — no domain library, no analysis. The examples below show how v0 proofs work with the Analysis101 domain library, where textbook names like `tends_to` and `limit_unique` replace Mathlib's namespace paths. These three examples cover the range of proof patterns: library application (T7b), epsilon-N argument with lean escapes (T9a), and theorem composition (T18). All three compile and verify end-to-end.

To compile these, use `--domain` to load the domain manifest:

```bash
docker exec v0c-dev python -m v0c compile tests/corpus/examples/T7_unique_limit_proof.v0 \
    --domain analysis101.domain.yaml --strict
```

### T7b: Uniqueness of Limits

If a sequence converges to both $a$ and $b$, then $a = b$.

```
world abbott.analysis as RA
module MVP.T7_UniqueLimit

theorem T7_unique_limit_proof(u: Nat -> Real, a: Real, b: Real)
    -> RA.tends_to(u, a) => RA.tends_to(u, b) => a = b:
    assume ha: RA.tends_to(u, a)
    assume hb: RA.tends_to(u, b)
    show a = b:
        apply RA.limit_unique
        exact ha
        exact hb
```

**What this demonstrates:**
- `world abbott.analysis as RA` selects the domain library with an alias
- `RA.tends_to` is a domain-library predicate (maps to `Filter.Tendsto` in Lean)
- `RA.limit_unique` is a bridge lemma — the proof delegates to the domain library
- Short proofs that apply library results are typical for one-step theorems

*(See `tests/corpus/examples/T7_unique_limit_proof.v0`)*

### T9a: Algebraic Limit Theorem (sum)

If $u_n \to a$ and $v_n \to b$, then $u_n + v_n \to a + b$. This is a full epsilon-N proof — the longest pattern in v0.

```
world abbott.analysis as RA
module MVP.T9_ALTSum

theorem T9_alt_sum(u: Nat -> Real, v: Nat -> Real,
    a: Real, b: Real)
    -> RA.tends_to(u, a) => RA.tends_to(v, b)
    => RA.tends_to(fun n => u(n) + v(n), a + b):
    assume hu: RA.tends_to(u, a)
    assume hv: RA.tends_to(v, b)
    show RA.tends_to(fun n => u(n) + v(n), a + b):
        assume eps : Real
        assume eps_pos : eps > 0
        have h_half : eps / 2 > 0:
            lean { linarith }
        have h_u := hu(eps / 2, h_half)
        have h_v := hv(eps / 2, h_half)
        obtain N1, hN1 from h_u
        obtain N2, hN2 from h_v
        use max(N1, N2)
        assume n : Nat
        assume hn : n >= max(N1, N2)
        lean {
  have hN1n := hN1 n (le_trans (le_max_left N1 N2) hn)
  have hN2n := hN2 n (le_trans (le_max_right N1 N2) hn)
  have heq : (u n + v n) - (a + b) = (u n - a) + (v n - b) := by ring
  rw [heq]
  exact lt_of_le_of_lt (abs_add_le _ _) (by linarith)
        }
```

**What this demonstrates:**
- Full epsilon-N argument structure: assume, split epsilon, obtain witnesses, combine bounds
- `obtain ... from` destructures existentials
- `lean { linarith }` escapes to Lean for arithmetic (`eps/2 > 0`)
- The final `lean { }` block handles the triangle inequality and bound combination — this is where v0's current expressiveness boundary lies, and `lean { }` is the honest escape

*(See `tests/corpus/examples/T9_alt_sum.v0`)*

### T18: Mean Value Theorem

If f is continuous on [a,b] and differentiable on (a,b), there exists c in (a,b) with f'(c) = (f(b) - f(a)) / (b - a).

```
world abbott.analysis as RA
module MVP.T18_MeanValueTheorem

theorem T18_mean_value_theorem(f: Real -> Real, f_prime: Real -> Real,
    a: Real, b: Real)
    -> a < b => ContinuousOn(f, Set.Icc(a, b))
    => (forall x: Real, Set.Ioo(a, b)(x) => RA.has_deriv_at(f, f_prime(x), x))
    => exists c: Real, Set.Ioo(a, b)(c)
       and f_prime(c) = (f(b) - f(a)) / (b - a):
    assume hab: a < b
    assume hcont: ContinuousOn(f, Set.Icc(a, b))
    assume hderiv: forall x: Real,
        Set.Ioo(a, b)(x) => RA.has_deriv_at(f, f_prime(x), x)
    show exists c: Real, Set.Ioo(a, b)(c)
        and f_prime(c) = (f(b) - f(a)) / (b - a):
        exact RA.mean_value_theorem(hab, hcont, hderiv)
```

**What this demonstrates:**
- `world abbott.analysis as RA` selects the domain library with an alias
- `ContinuousOn`, `Set.Icc`, `Set.Ioo` are Lean names available via the domain library's namespace opens
- `RA.has_deriv_at` uses the domain prefix explicitly — both forms work. See the [Library Reference](library-reference.md) API table for canonical v0 names
- The proof delegates to a bridge lemma — the real work is in the domain library's bridge to Mathlib
- This is one of 19 canonical theorems that verify end-to-end

*(See `tests/corpus/examples/T18_mean_value_theorem.v0`)*

## More verified examples

30 files in `tests/corpus/snippets/` pass strict Lean verification. The table below highlights 19, ordered by complexity (all paths relative to repo root):

| File | Constructs demonstrated |
|------|------------------------|
| `verify_identity.v0` | `exact` — trivial identity proof |
| `verify_implication.v0` | `assume`, `exact` — modus ponens |
| `verify_apply_chain.v0` | `apply`, `exact` — function application |
| `verify_conjunction.v0` | `constructor`, `exact` — and introduction |
| `verify_have_block.v0` | `have` block with proof |
| `verify_have_by.v0` | `have` with inline `by` justification |
| `verify_let.v0` | `let` binding |
| `verify_show.v0` | `show` with proof block |
| `verify_suffices_named.v0` | `suffices` with named hypothesis |
| `verify_cases_destruct.v0` | `cases` destructuring (and elimination) |
| `verify_cases_branch.v0` | `cases` with branches (or commutativity) |
| `verify_by_cases.v0` | `by_cases` / `either` classical case split |
| `verify_rewrite.v0` | `rewrite` |
| `verify_calc.v0` | `calc` chain |
| `verify_induction.v0` | `induction` on `Nat` |
| `verify_iff_prop.v0` | `<=>` (iff) introduction |
| `verify_not_prop.v0` | `not` introduction |
| `verify_forall_prop.v0` | `forall` instantiation |
| `verify_lean_escape.v0` | `lean { }` escape hatch |

## What next

- [Language Reference](language-reference.md) — full syntax catalog for every construct
- [Learning Guide](learning-guide.md) — proof patterns by goal shape, quick reference card
- [Value Evidence](value-evidence.md) — all 21 verified proofs side-by-side in English, Lean, and v0
