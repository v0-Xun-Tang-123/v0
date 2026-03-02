# Architecture

## Compiler pipeline

v0 compiles through a 6-stage pipeline. Each stage has a single responsibility, clean input/output boundaries, and no backdoors between non-adjacent stages.

```
v0 source
  │
  ▼
A. Parser (Lark)        v0 source → CST
  │
  ▼
B. AST Builder          CST → typed AST + step IDs
  │
  ▼
C. Lean Emitter         AST → .lean + source map
  │
  ▼
D. Lean Verifier        runs Lean, captures JSON
  │
  ▼
E. Error Mapper         Lean errors → v0 step IDs
  │
  ▼
F. Gap Reporter         draft-mode gap extraction
```

### Stage responsibilities

#### A. Parser (Lark)

**Input:** raw v0 source text (`.v0` file)
**Output:** concrete syntax tree with line/column metadata

- Enforces indentation-based blocks
- Recognizes keywords and operators
- Produces syntax errors with location
- Does **not** validate names or semantics

#### B. AST Builder

**Input:** CST
**Output:** typed AST with `StepId` and `SourceSpan` on every node

- Attaches source spans to every node
- Assigns step IDs (explicit `@label` or compiler-generated)
- Enforces structural invariants (one world per file, import ordering, unique step labels)

#### C. Lean Emitter

**Input:** AST + domain library manifest
**Output:** `.lean` file + source map

- Inserts step markers (comments) near each v0 step
- Produces a source map: v0 step IDs → Lean line numbers
- Deterministic: same input always produces byte-identical output
- **Emitter never calls Lean.** It only produces text.

#### D. Lean Verifier

**Input:** `.lean` file + pinned Lean toolchain
**Output:** Lean JSON messages (success/errors)

- Runs `lake env lean --json` on the emitted file
- Captures structured output (blocking `subprocess.run` — no polling)
- Default timeout: 60 seconds per file (`--timeout` flag overrides)
- **Verifier never knows v0 syntax.** It only knows Lean.

#### E. Error Mapper

**Input:** Lean JSON messages + source map
**Output:** v0-level diagnostics (step ID + category + message)

- Maps Lean line numbers back to v0 step IDs via the source map
- Classifies errors into categories (type mismatch, missing lemma, rewrite failure, unknown)
- Parse errors and emit errors are caught before verification and don't reach the mapper

#### F. Gap Reporter

**Input:** draft-mode Lean output + source map
**Output:** structured gap report (JSON)

- Each gap has: stable ID, goal type, local context, v0 step location
- Gap report is machine-readable for AI agents
- The `v0_gap` Lean tactic extracts goal and context at each sorry site
- Stability harness verifies reports are deterministic across runs

### Module boundaries (enforced)

Emit never calls Lean; Verify never knows v0; Error Mapper reads only the source map. See [Module boundaries](#module-boundaries) below for the full rules and testing implications.

### Python package structure

```
v0c/
├── syntax/        # Parser (Lark grammar), CST
├── ast/           # AST nodes, builder, step IDs
├── emit/          # Lean emitter, source map
├── verify/        # Lean runner, JSON parser
├── diagnostics/   # Error mapper, error categories
├── sourcemap/     # v0 step ID ↔ Lean line mapping
├── gap_reporter.py  # Gap report builder (crosses emit/verify)
└── stability.py     # Determinism checker for gap reports
```

## CLI reference

```bash
# Parse only (no Lean)
python -m v0c parse input.v0

# Compile to Lean
python -m v0c compile input.v0 -o output.lean

# Compile with a domain library
python -m v0c compile input.v0 -o output.lean --domain analysis101.domain.yaml

# Compile + verify (draft mode — sorry allowed)
python -m v0c compile input.v0 -o output.lean --verify

# Compile + verify (strict — sorry rejected)
python -m v0c compile input.v0 -o output.lean --strict

# Compile + verify + gap report (single Lean invocation)
python -m v0c compile input.v0 -o output.lean --verify --gap-report

# Override verification timeout (default 60s)
python -m v0c compile input.v0 -o output.lean --verify --timeout 120

# Machine-readable error output
python -m v0c compile input.v0 -o output.lean --verify --json-errors

# Standalone gap report (JSON to stdout)
python -m v0c gap-report input.v0

# Search the domain manifest
python -m v0c manifest search "tends_to"

# Batch mode (separate module, not a subcommand)
python -m v0c.batch file1.v0 file2.v0 --verify --threads 4 --json

# Disable / clear verification cache
python -m v0c compile input.v0 -o output.lean --verify --no-cache
python -m v0c compile input.v0 -o output.lean --verify --clear-cache
```

### Verification cache

Results are cached by SHA-256 of the Lean source + toolchain version + lakefile. Cache is stored in `{workspace}/.v0c_cache/verify.db` (SQLite, 500-entry cap, FIFO eviction). The cache is workspace-local and invalidates automatically when Lean source, toolchain, or dependencies change. Computing the cache key reads `lean-toolchain` and `lakefile.lean` from disk on each invocation.

The `gap-report` subcommand does not use the verification cache — it always invokes Lean, since gap extraction requires fresh tactic output.

## Version pinning

v0 pins its Lean and Mathlib versions explicitly:

| Component | Version | Where |
|-----------|---------|-------|
| Lean 4 | v4.27.0 | `v0/lean/lean-toolchain` |
| Mathlib | v4.27.0 | `v0/lean/lakefile.lean` (`require mathlib from git ... @ "v4.27.0"`) |
| Python | 3.9+ | `pyproject.toml` |
| Lark (parser) | ≥1.1 | `pyproject.toml` |

**Why pin?** Mathlib changes frequently — lemma names move, signatures change, definitions get refactored. A floating dependency would break bridge lemmas silently. Pinning means the 19 canonical proofs verify against a known Mathlib snapshot.

**Upgrading.** To upgrade Mathlib, change the version in `lean-toolchain` and `lakefile.lean`, run `lake update`, rebuild, and re-verify all canonical theorems. Bridge lemmas may need adjustments if Mathlib renamed or restructured the underlying constants.

## Module boundaries

v0's compiler is split into modules with strict boundaries. These boundaries exist to make each module independently testable and to prevent the kind of tangling that kills single-maintainer projects.

### The rules

| Module | Can access | Cannot access |
|--------|-----------|---------------|
| `v0c.syntax` | Raw source text | AST, Lean, domain library |
| `v0c.ast` | CST from parser | Lean, domain library |
| `v0c.emit` | AST, domain manifest | Lean binary, v0 source |
| `v0c.verify` | `.lean` files | v0 source, AST, domain library |
| `v0c.diagnostics` | Lean JSON, source map | v0 source, AST |
| `v0c.sourcemap` | Step IDs, Lean line ranges | Everything else |

### Why these boundaries matter

**Emit never calls Lean.** You can test the emitter without installing Lean. The emitter's job is to produce text. If the text is wrong, that's the emitter's fault. If Lean rejects correct text, that's the verifier's problem.

**Verify never knows v0 syntax.** The verifier takes a `.lean` file path and returns structured JSON. It works on any Lean file, not just ones produced by v0. This means you can test it with hand-written Lean files.

**Error Mapper consumes only the source map and Lean JSON.** It does not re-parse v0 source. If the source map is wrong, errors point to the wrong step — and the source map is testable independently.

### Testing implications

Each module has its own test surface:

- **Parser tests:** v0 source → CST. No Lean needed.
- **AST tests:** CST → AST. Check step IDs, source spans, structural invariants.
- **Emitter tests:** AST → Lean text. Compare against golden `.lean` files. No Lean binary needed.
- **Verifier tests:** Hand-written `.lean` files → JSON output. No v0 source needed.
- **Error mapper tests:** Synthetic Lean JSON + synthetic source maps → v0-level diagnostics.
- **Integration tests:** v0 source → full pipeline → diagnostics. Requires Lean.

## Gap reports

In draft mode, unfinished proof steps produce structured gap reports instead of errors. The gap reporter collects goal types and local context into JSON.

### What a gap contains

Each gap has:

| Field | Type | Description |
|-------|------|-------------|
| `gap_id` | string | Unique gap identifier (e.g., `"gap_s1"`, `"gap_s1_2"` for duplicates) |
| `step_id` | string | The v0 step where the gap occurs |
| `goal` | string | The Lean goal type at that point |
| `context` | list | Local hypotheses in scope |
| `source_span` | object | File, line, column range in v0 source |
| `v0_source` | string | The v0 source text at this gap |
| `solvability` | string | Estimated difficulty: `local_syntax`, `local_semantic`, `strategy`, or `unknown` |
| `tactic` | string | (Optional) Tactic name if the gap is a sorry-filled tactic step |

### Example gap report

```json
{
  "file": "tests/gap_corpus/gap_single_01.v0",
  "sorry_count": 1,
  "gap_count": 1,
  "gaps": [
    {
      "gap_id": "gap_s1",
      "step_id": "simple_hole.1",
      "goal": "P",
      "context": [
        "P : Prop",
        "h : P"
      ],
      "source_span": {
        "line": 4,
        "col": 4,
        "end_line": 4,
        "end_col": 14
      },
      "v0_source": "sorry",
      "solvability": "local_semantic"
    }
  ]
}
```

### How gaps are created

In v0 source, a gap is an explicit `hole` or `gap` statement:

```
hole H1: "show the bound on 1/n"
gap @H1 "show the bound on 1/n"
```

The compiler emits `v0_gap "step_id"; sorry` in Lean. The `v0_gap` tactic (a Lean metaprogram in `lean/V0/GapTactic.lean`) extracts the goal type and local context at each sorry site, outputting structured messages that the gap reporter parses into JSON.

### Using gap reports

**For humans:** the gap report tells you what remains to prove and what tools you have available (the context).

**For AI agents:** the gap report is a machine-readable work list. Each gap specifies exactly what Lean needs proved and what hypotheses are in scope. An agent can attempt to fill gaps one at a time and measure progress by tracking gap count over time.

### Stability

Gap IDs are stable across edits that don't change the proof structure. If you add a hypothesis before a gap, the gap keeps its ID. This stability is critical for:
- Tracking progress across sessions
- Agent planning ("fill gap H12 from last run")
- Benchmark comparisons ("sorry count went from 8 to 3")

## Error handling

v0 maps Lean's error messages back to v0 proof steps. The user sees v0 step IDs and short descriptions, not raw Lean output.

*See `v0c/diagnostics/mapper.py` and `tests/corpus/failing/` for test cases.*

### Error flow

1. The compiler emits a `.lean` file with step markers
2. Lean verifies and reports errors with Lean line numbers
3. The error mapper uses the source map to find the v0 step ID
4. The error is classified into a category
5. The user sees: step ID + category + short message

### Error categories

Parse errors and emit errors are caught before Lean verification and reported directly. The error mapper classifies Lean verification errors into these categories:

| Category | What it means | Example |
|----------|--------------|---------|
| `type_error` | Lean type mismatch | Expected `Real`, got `Nat` at step T9.5 |
| `missing_lemma` | Referenced lemma not in scope | `foo_lemma` not found at step T7.4 |
| `rewrite_fail` | Rewrite didn't apply | Could not rewrite with `h` at step T18.2 |
| `tactic_fail` | Tactic failed (`simp`, `omega`, `ring`, `linarith`) | `omega` failed at step T7.6 |
| `unknown_domain_name` | Name not in domain manifest | `foo` not in Analysis101 (did you mean: `foo_bar`?) |
| `bridge_mismatch` | Bridge lemma type mismatch | Bridge for `tends_to` expects different signature |
| `missing_import` | Required import not found | Module `Mathlib.Topology` not imported |
| `unknown` | Unclassified Lean error | (includes raw Lean message) |

When an unknown domain name is detected, the error includes fuzzy-match suggestions from the manifest (Levenshtein distance ≤ 3, top 2 matches).

### Source map

The source map connects v0 step IDs to Lean line numbers. It is stored as a flat JSON list of per-line entries. When Lean reports an error at line 47, the error mapper finds the source map entry with the nearest Lean line. It searches backward first (toward line 1), then forward, accepting the first match within 15 lines (`_MAX_DISTANCE` in `mapper.py`).

Step markers in the emitted Lean look like:

```lean
exact div_le_div_of_le_left ... -- v0:T7.3
```

Each source map entry has this structure:

```json
{
  "lean_line": 5,
  "step_id": "identity.1",
  "v0_span": {
    "start_line": 2,
    "start_col": 4,
    "end_line": 2,
    "end_col": 11
  },
  "kind": "lean_block"
}
```

The `kind` field is optional and present only for `lean { }` escape blocks (used to annotate error messages with "(inside lean block)").

### Lean escape hatch errors

Errors inside `lean { ... }` blocks are reported at the containing v0 step with the note "(inside lean block)" and include the original Lean error text.
