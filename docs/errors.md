# Error Catalog

v0 maps Lean errors back to your proof steps. You see a v0 step ID and a short message — not raw Lean output.

## How errors work

1. You compile a `.v0` file with `--verify` or `--strict`
2. The compiler emits Lean and runs it
3. If Lean reports errors, the error mapper classifies each one and points to the v0 step that caused it

Each error has:
- **Step ID** — which proof step failed (e.g., `T7.3`)
- **Category** — what kind of error
- **Solvability** — how hard the fix is (`local_syntax`, `local_semantic`, or `strategy`)
- **Message** — short description plus raw Lean details

## Error categories

### type_error

**What it means:** The expression has the wrong type for this position.

**Solvability:** `local_semantic` — fix this expression or add a type annotation.

**Example:**

```
theorem wrong_type(P : Prop, Q : Prop, h : P) -> Q:
    exact h
```

Error: `Type mismatch. The expression doesn't match what's expected here.`

You have `h : P` but the goal is `Q`. You need either a different hypothesis or a function `P -> Q`.

**Lean patterns:** `type mismatch`, `has type`, `expected type`, `failed to synthesize`, `could not unify`

---

### missing_lemma

**What it means:** You referenced a name that Lean doesn't know about.

**Solvability:** `local_syntax` — check spelling or imports.

**Example:**

```
theorem uses_nonexistent(P : Prop, h : P) -> P:
    exact nonexistent_lemma(h)
```

Error: `Unknown name. Check spelling or import.`

The name `nonexistent_lemma` isn't in scope. Check spelling, or add it to the domain manifest if it should exist.

**Lean patterns:** `unknown identifier`, `unknown constant`

---

### rewrite_fail

**What it means:** A `rewrite` step couldn't find the expected pattern in the goal.

**Solvability:** `local_semantic` — the pattern wasn't found.

**Example:**

```
theorem bad_rewrite(a b : Nat, h : a = b) -> b = a:
    rewrite [Nat.add_comm]
```

Error: `Rewrite failed. The pattern wasn't found in the goal.`

The goal is `b = a` but `Nat.add_comm` rewrites `a + b` to `b + a`. You need `Eq.symm h` or `rw [eq_comm]`.

**Lean patterns:** `rewrite` + `failed`, `invalid rewrite`

---

### tactic_fail

**What it means:** A tactic (`simp`, `omega`, `ring`, `linarith`) ran but couldn't close the goal.

**Solvability:** `strategy` — a different proof approach may be needed.

**Example:**

```
theorem hard_goal(n : Nat) -> n * n >= 0:
    omega
```

Error: `Tactic couldn't finish the proof. A different approach may be needed.`

`omega` handles linear arithmetic over integers and naturals but not multiplication. Try `exact Nat.zero_le _` or a different tactic.

**Lean patterns:** `unsolved goals`, `could not prove`, `tactic failed`, `made no progress`, `is false`

---

### unknown_domain_name

**What it means:** You used a name that isn't in the domain manifest.

**Solvability:** `local_syntax` — check spelling. The error includes suggestions.

**Example:**

```
world RA

theorem example -> tends_too(u, a):
    sorry
```

Error: `Unknown name in domain library. Check spelling. Did you mean: tends_to?`

The fuzzy matcher compares your name against all manifest entries (Levenshtein distance ≤ 3) and suggests the closest matches.

---

### bridge_mismatch

**What it means:** A bridge lemma exists but the types don't match how you're using it.

**Solvability:** `local_semantic` — your expression's type doesn't match the bridge signature.

This usually means you have the right concept name but wrong argument types. Check the bridge lemma signature in the [Library Reference](library-reference.md).

---

### missing_import

**What it means:** The concept you're using requires a `world` declaration that isn't present.

**Solvability:** `local_syntax` — add `world RA` at the top of your file.

---

### unknown

**What it means:** A Lean error that doesn't match any known pattern.

**Solvability:** `unknown` — the raw Lean message is included.

If you see this, the error classifier doesn't cover this pattern yet. The raw Lean output is included so you can still diagnose the problem.

**Recovery:** Wrap the failing step in a `lean { }` escape block and write the proof step in raw Lean. For example, if `calc ... by linarith` triggers an `unknown` error, replace it with `lean { linarith }`. See also [Limitations](limitations.md) for cases where v0 cannot express the construct at all.

## Solvability levels

| Level | Meaning | Action |
|-------|---------|--------|
| `local_syntax` | Fix the text on this line | Check spelling, add imports |
| `local_semantic` | Fix this expression | Change the term or add annotations |
| `strategy` | Try a different proof plan | Rethink the approach, try different tactics |
| `unknown` | Unclassified | Read the raw Lean message |

## Compiler failure modes

Not all failures are proof errors. The compiler itself can fail before Lean ever runs:

### Parse error

**When:** the v0 source has invalid syntax (bad indentation, missing colons, unrecognized keywords).

**What you see:** a parse error with line and column numbers pointing to the v0 source. Lean is never invoked.

**Common causes:**
- Missing trailing `:` after `have`, `show`, `cases`, `suffices`, `by_cases` block headers
- Inconsistent indentation (mixing tabs and spaces, or wrong indent level)
- Using `theorem t -> P:` without parentheses — use `theorem t() -> P:` or the two-block form

### Emit error

**When:** the AST is valid but the emitter cannot produce Lean (e.g., an unresolved domain name with no `world` declaration).

**What you see:** an emit-stage error. Lean is never invoked.

### Lean binary not found

**When:** the `lean` binary is not on `PATH` or `lake env lean` fails.

**What you see:** a subprocess error. This means the Lean toolchain is not installed or not configured. See the [Tutorial](tutorial.md) for installation instructions.

### Lean timeout

**When:** Lean verification takes longer than the configured timeout (default: 60 seconds per file).

**What you see:** a timeout error. This can happen with large proofs or when Lean's elaborator is exploring many possibilities. Try breaking the proof into smaller lemmas or providing more type annotations to reduce elaboration work.

### Lakefile / dependency error

**When:** `lake build` fails because of missing Mathlib dependencies, version mismatches, or corrupted `.lake` cache.

**What you see:** a Lake error message. Run `lake update` and `lake build` in the `v0/lean/` directory to fix dependency issues. See [Architecture](internals.md) for version pinning details.

## Getting machine-readable errors

```bash
python -m v0c compile input.v0 -o output.lean --verify --json-errors
```

This outputs errors as JSON with `step_id`, `category`, `solvability`, `short_message`, `suggestions`, and `raw_message` fields.

## Gap reports

When a proof has unfinished steps (draft mode), the gap reporter extracts what Lean knows at each gap: the goal type, local context, source location, and solvability estimate. This is the primary feedback channel for an LLM iterating on a proof.

**Terminology:** In v0, use `hole` (or `gap`) to mark unfinished steps. These compile to Lean's `sorry`. When reading gap reports, `sorry_count` refers to the number of `hole`/`gap` markers in your v0 source.

### Generating a gap report

**Via the compile command** (writes `.gaps.json` alongside the output, single Lean invocation):

```bash
python -m v0c compile input.v0 -o output.lean --verify --gap-report
# Output: output.lean.gaps.json (same directory as -o target)
```

**Via the dedicated subcommand** (prints JSON to stdout, separate Lean invocation, does not use verification cache):

```bash
python -m v0c gap-report input.v0 [--workspace lean/] [--timeout 60]
```

If the file has no `sorry`, the gap report is empty and prints a notice.

### JSON schema

Top-level fields:

| Field | Type | Description |
|-------|------|-------------|
| `file` | string | Path to the original v0 source file |
| `sorry_count` | int | Total `sorry` sites detected by Lean |
| `gap_count` | int | Number of gaps with extracted goal information |
| `gaps` | array | One entry per gap (see below) |

Per-gap fields:

| Field | Type | Description |
|-------|------|-------------|
| `gap_id` | string | Unique gap identifier (e.g., `gap_s1`, `gap_s1_2` for duplicates) |
| `step_id` | string | The v0 proof step containing this sorry |
| `goal` | string | The Lean goal type at this sorry site |
| `context` | array of strings | Local hypotheses available (e.g., `["h : P", "n : ℕ"]`) |
| `source_span` | object | v0 source location: `{line, col, end_line, end_col}` |
| `v0_source` | string | The v0 source text at this gap |
| `solvability` | string | Estimated difficulty: `local_syntax`, `local_semantic`, `strategy`, or `unknown` |
| `tactic` | string | (Optional) Tactic name if the gap is a sorry-filled tactic step |

### Example output

```json
{
  "file": "example.v0",
  "sorry_count": 1,
  "gap_count": 1,
  "gaps": [
    {
      "gap_id": "gap_s1",
      "step_id": "s1",
      "goal": "⊢ ∀ (n : ℕ), a n ≤ x ∧ x ≤ b n",
      "context": [
        "a b : ℕ → ℝ",
        "hab : ∀ (n : ℕ), a n ≤ b n",
        "x : ℝ := iSup a"
      ],
      "source_span": {"line": 8, "col": 4, "end_line": 8, "end_col": 20},
      "v0_source": "sorry",
      "solvability": "strategy"
    }
  ]
}
```

### Using gap reports in an LLM loop

The gap report is designed to be pasted into an LLM prompt. A typical iteration:

1. LLM writes a v0 proof with `sorry` for steps it can't fill
2. Compiler generates a gap report
3. Feed each gap's `goal` and `context` back to the LLM: "Fill this gap. Goal: `⊢ P`. Available: `h : P ∧ Q`."
4. LLM replaces the sorry with a proof attempt
5. Repeat until all gaps are closed or a budget is exhausted

The `solvability` field helps prioritize: `local_syntax` gaps (typos, missing imports) are quick wins; `strategy` gaps may need a different proof approach.
