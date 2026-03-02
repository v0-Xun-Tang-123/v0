# Library Reference

## Domain libraries

A domain library is a compiler configuration that pins what v0 authors can name and invoke. It is **not** a Lean library — it's a YAML manifest that tells the compiler how to translate v0 names to Lean code.

### What a domain library pins

1. **Canonical definitions** — types, predicates, constructors, and functions exposed to v0 code
2. **Canonical lemmas** — theorems and helper lemmas that v0 proofs may invoke by name
3. **Notation table** — the v0 syntax for mathematical expressions
4. **Import policy** — which Lean modules are imported and which namespaces are opened

### How it works

The manifest is the single source of truth for name resolution. If a v0 program references a name not in the manifest, compilation fails with a "missing name" error pointing to the v0 step.

The compiler never searches Mathlib. If a lemma is needed, the manifest must name it explicitly, or name a wrapper that the domain library provides.

### Mapping styles

**Direct mapping:** v0 name maps to a Lean constant.

```yaml
- v0_name: "Set.Icc"
  lean_target: "Set.Icc"
  mapping: direct
```

**Template mapping:** v0 name maps to a Lean expression with placeholders.

```yaml
- v0_name: "tends_to"
  lean_target: "Filter.Tendsto"
  call_pattern: "Filter.Tendsto {0} Filter.atTop (nhds {1})"
  mapping: template
```

### Bridging Mathlib and textbooks

The key challenge: Mathlib uses filter-based definitions (abstract, general) while textbooks use epsilon-delta definitions (concrete, specific). Bridge lemmas prove these are equivalent.

For example, `tends_to(u, a)` in v0 means `Filter.Tendsto u atTop (nhds a)` in Lean. The bridge lemma `tends_to_to_epsN` converts this to the epsilon-N form that textbook proofs use. Mathlib already has these equivalences (`Metric.tendsto_atTop`).

### Available libraries

| Library | Domain | Status |
|---------|--------|--------|
| Analysis101 | Real analysis (Abbott ch. 1–5) | Complete (76 entries, bridge audit: 76 green, 0 yellow). Covers completeness through MVT — not all of Abbott. |

### Creating a new domain library

Domain libraries use YAML manifests (`*.domain.yaml`). A minimal entry looks like:

```yaml
entries:
  - v0_name: "tends_to"
    lean_target: "Filter.Tendsto"
    mapping: template
    call_pattern: "Filter.Tendsto {0} Filter.atTop (nhds {1})"
    category: predicate
    notes: "sequence convergence"
```

See `analysis101.domain.yaml` for the full format. Each entry maps a v0 name to a Lean name with a bridge lemma.

#### Field reference

| Field | Required | Description |
|-------|----------|-------------|
| `v0_name` | yes | Name used in v0 source (e.g. `tends_to`) |
| `lean_target` | yes | Lean constant emitted (e.g. `Filter.Tendsto`) |
| `mapping` | yes | `direct` (emit lean_target), `abbrev` (emit v0_name via `open`), or `bridge` (emit v0_name, resolved via bridge file) |
| `call_pattern` | no | Argument layout showing where user arguments go (e.g. `Filter.Tendsto {0} Filter.atTop (nhds {1})`). Used by `v0c manifest --search` for display. Not used during compilation — the emitter resolves names via `mapping` type. |
| `bridge_lemma` | no | Name of the bridge lemma connecting Mathlib and textbook forms |
| `chapter` | no | Abbott chapter number (default: 0) |
| `abbott_ref` | no | Abbott theorem/definition reference (default: empty) |
| `notes` | no | Free-text description |

### Writing a bridge lemma

A bridge lemma proves that a Mathlib definition is equivalent to its textbook form. Here is a worked example.

**Goal:** Let v0 proofs use epsilon-N convergence (`∀ ε > 0, ∃ N, ∀ n ≥ N, |u(n) - a| < ε`) while Mathlib uses filters (`Filter.Tendsto u atTop (nhds a)`).

**Step 1: Find the Mathlib equivalence.** Search Mathlib for the textbook form. For sequence convergence, `Metric.tendsto_atTop` states:

```lean
Filter.Tendsto u atTop (nhds a) ↔ ∀ ε > 0, ∃ N, ∀ n ≥ N, dist (u n) a < ε
```

**Step 2: Write the bridge file.** Create `V0/Bridge/TendsTo.lean`:

```lean
import Mathlib.Topology.MetricSpace.Basic

theorem tends_to_to_epsN {u : ℕ → ℝ} {a : ℝ}
    (h : Filter.Tendsto u Filter.atTop (nhds a)) :
    ∀ ε > 0, ∃ N, ∀ n, n ≥ N → |u n - a| < ε := by
  rw [Metric.tendsto_atTop] at h
  intro ε hε
  obtain ⟨N, hN⟩ := h ε hε
  exact ⟨N, fun n hn => by rw [Real.dist_eq] at hN; exact hN n hn⟩
```

**Step 3: Add the reverse direction** (`epsN_to_tends_to`) so proofs can convert both ways.

**Step 4: Add manifest entries.** In `analysis101.domain.yaml`:

```yaml
- v0_name: "tends_to_to_epsN"
  lean_target: "tends_to_to_epsN"
  mapping: bridge
  bridge_lemma: "tends_to_to_epsN"
  chapter: 2
  abbott_ref: "2.2"
```

**Step 5: Run the bridge audit** (`v0c bridge-audit`) to verify the bridge compiles against Mathlib. The audit checks every bridge file with `#check` and reports green/yellow/red.

**Testing:** Add a v0 proof that uses the new bridge lemma to `tests/corpus/snippets/` and run `make test` to verify end-to-end.

### Testing a new domain library

A new domain library needs four layers of tests. Analysis101's test suite illustrates each layer.

**1. Manifest loading and lookup** (`test_domain.py`). Load the YAML, check for duplicates, verify known entries resolve to the correct `lean_target` and `mapping` type. These are fast unit tests.

**2. Bridge drift detection** (`test_bridge_drift.py`). Verify the bridge audit file stays consistent with the manifest and that version pins (lean-toolchain, lakefile, manifest `mathlib_tag`) all agree. Catches the case where someone updates Mathlib but forgets to re-run the bridge audit.

**3. Corpus verification** (`test_corpus.py`). For each target theorem, write a `.v0` proof in `tests/corpus/snippets/`. The test suite compiles, emits Lean, and verifies against the Lean workspace. These tests are slow (they invoke Lean) and are marked `@pytest.mark.lean`.

**4. Round-trip and determinism**. The emitter must produce identical Lean output on repeated runs. `test_emit.py` covers this for existing constructs. Add similar tests for any new emission patterns your domain introduces.

Run the layers separately:

```bash
# Fast tests only (no Lean)
make test-fast

# Full suite including Lean verification
make test

# Just your domain's corpus files
pytest tests/test_corpus.py -k "your_domain_prefix" -m lean
```

### Upgrading the Lean toolchain

When a new Lean version is released, three files must change together:

| File | What to change |
|------|----------------|
| `lean/lean-toolchain` | `leanprover/lean4:vX.Y.Z` |
| `lean/lakefile.lean` | `require mathlib from git ... @ "vX.Y.Z"` |
| `.devcontainer/Dockerfile` | `ARG LEAN_VERSION=vX.Y.Z` |

**Order of operations:**

1. Update `lean/lean-toolchain` to the new version.
2. Update `lean/lakefile.lean` to require a Mathlib tag matching the new Lean version. Check [Mathlib releases](https://github.com/leanprover-community/mathlib4/tags) for the latest tag compatible with your Lean version.
3. Run `lake update && lake exe cache get && lake build` in `lean/`. This rebuilds the Lean workspace against the new Mathlib. If bridge files break, fix them now.
4. Run `make test`. Re-verify all corpus proofs against the new toolchain. The bridge drift tests (`test_bridge_drift.py`) will fail if version pins are inconsistent.
5. Run `v0c bridge-audit` to regenerate `bridge-audit.json`. Any yellow or red entries indicate bridge lemmas that no longer compile against the new Mathlib version.
6. Update `.devcontainer/Dockerfile` with the new `LEAN_VERSION` arg and rebuild the container.

**What breaks during upgrades:**

- **Bridge lemmas** are the most fragile layer. Mathlib refactors (renamed theorems, changed APIs) break them. The bridge audit is the diagnostic — fix reds and yellows before merging.
- **Domain manifest entries** break if a `lean_target` is renamed in Mathlib. The bridge audit catches this too.
- **The compiler itself** is unlikely to break — it emits standard Lean tactic mode, which is stable across versions.
- **Test corpus proofs** may break if Mathlib changes behavior (e.g. `linarith` no longer closes a goal). Re-verify all corpus proofs after the upgrade.

## Analysis101 — Real Analysis Domain Library

Analysis101 is v0's first domain library. It covers undergraduate real analysis as presented in Abbott's *Understanding Analysis*, targeting 19 theorems from completeness through the Mean Value Theorem.

Status: complete. 76 entries in manifest, bridge audit done (76 green, 0 yellow, 0 red). The tables below are the live API.

### Scope

- 76 entries (types, predicates, constructors, functions, bridge lemmas)
- 19 target theorems (T1–T19)
- ~20 bridge lemmas connecting textbook and Mathlib definitions
- ~20 glue lemmas for common algebraic and inequality steps

### Definitions

The definitions fall into these categories:

#### Basic types and sets

| v0 name | Lean target | Category |
|---------|------------|----------|
| `Real` | `Real` | Type |
| `Nat` | `Nat` | Type |
| `Set[Real]` | `Set Real` | Type |
| `Icc(a, b)` | `Set.Icc a b` | Constructor |
| `Ioo(a, b)` | `Set.Ioo a b` | Constructor |
| `Ico(a, b)` | `Set.Ico a b` | Constructor |

#### Sequences and limits

| v0 name | Lean target | Category |
|---------|------------|----------|
| `tends_to(u, a)` | `Filter.Tendsto u atTop (nhds a)` | Predicate |
| `is_cauchy(u)` | `CauchySeq u` | Predicate |
| `bounded(u)` | `Bornology.IsBounded (Set.range u)` | Predicate |
| `bounded_above(S)` | `BddAbove S` | Predicate |
| `monotone(u)` | `Monotone u` | Predicate |

#### Continuity

| v0 name | Lean target | Category |
|---------|------------|----------|
| `continuous_at(f, a)` | `ContinuousAt f a` | Predicate |
| `continuous_on(f, S)` | `ContinuousOn f S` | Predicate |
| `uniform_continuous_on(f, S)` | `UniformContinuousOn f S` | Predicate |

#### Differentiation

| v0 name | Lean target | Category |
|---------|------------|----------|
| `differentiable_at(f, a)` | `DifferentiableAt Real f a` | Predicate |
| `differentiable_on(f, S)` | `DifferentiableOn Real f S` | Predicate |
| `has_deriv_at(f, f', a)` | `HasDerivAt f f' a` | Predicate |
| `deriv(f, a)` | `deriv f a` | Function |

#### Completeness and compactness

| v0 name | Lean target | Category |
|---------|------------|----------|
| `sup(S)` | `sSup S` | Function |
| `inf(S)` | `sInf S` | Function |
| `is_upper_bound(S, x)` | `x ∈ upperBounds S` | Predicate |
| `is_compact(S)` | `IsCompact S` | Predicate |

### Bridge lemmas

These convert between Mathlib's filter definitions and textbook epsilon-delta/epsilon-N forms.

| Bridge lemma | Connects | Mathlib source |
|-------------|----------|---------------|
| `tends_to_iff_tendsto` | `tends_to u a` ↔ `Filter.Tendsto u atTop (nhds a)` | `Metric.tendsto_atTop` |
| `continuous_at_iff_ContinuousAt` | `continuous_at f a` ↔ `ContinuousAt f a` | `Metric.continuousAt_iff` |

Both are bidirectional (`↔`). In practice, v0 proofs work directly with the `tends_to` and `continuous_at` definitions (which are already in epsilon-N / epsilon-delta form). The bridge iffs are used internally by domain library lemmas.

### Target theorems (T1–T19)

| # | Theorem | Abbott ref |
|---|---------|-----------|
| T1 | Nested Interval Property | 1.4.1 |
| T2 | Archimedean Property | 1.4.2 |
| T3 | Density of Q in R | 1.4.3 |
| T4 | Monotone Convergence Theorem (no independent proof; subsumed by T9b) | 2.4.2 |
| T5 | Bolzano-Weierstrass (every bounded sequence has a convergent subsequence) | 2.5.5 |
| T6 | Cauchy Criterion | 2.6.4 |
| T7a | Limit of 1/n → 0 | 2.2.4 |
| T7b | Uniqueness of Limits | 2.2.7 |
| T7c | Eventually Positive | Ex. 2.3.3 |
| T8 | Algebraic Limit Theorem (product) | 2.3.3 |
| T9a | Algebraic Limit Theorem (sum) | 2.3.3 |
| T9b | Monotone Convergence Theorem | 2.4.2 |
| T10 | Order Limit Theorem | 2.3.4 |
| T11 | Squeeze Theorem | 2.3.3 |
| T12 | Continuity preserves limits | 4.3.2 |
| T13 | Extreme Value Theorem | 4.4.2 |
| T14 | Preservation of Compact Sets (covered by T18a) | 4.4.2 |
| T15 | Heine-Cantor (continuous on closed interval is uniformly continuous) | 4.4.8 |
| T16 | Differentiable implies continuous | 5.2.3 |
| T17 | Chain Rule | 5.2.5 |
| T18a | Intermediate Value Theorem | 4.5.1 |
| T18b | Mean Value Theorem | 5.3.3 |
| T19 | Darboux's Theorem | 5.2.7 |

### What Analysis101 does not cover

Analysis101 targets Abbott's *Understanding Analysis* — undergraduate single-variable real analysis. It does not include:

- **Measure theory** — Lebesgue measure, integration, L^p spaces
- **Complex analysis** — holomorphic functions, contour integration
- **Multivariable calculus** — partial derivatives, multiple integrals, Stokes' theorem
- **Topology beyond metric spaces** — general topological spaces, nets, filters (Mathlib uses filters internally, but Analysis101 hides them behind bridge lemmas)
- **Abstract algebra** — groups, rings, fields, modules

These would be separate domain libraries with their own manifests and bridge lemmas. The compiler handles any domain library — only the YAML manifest and bridge files change.

See [Limitations](limitations.md) for what the v0 language itself cannot express.

For compiler internals and module boundaries, see [Architecture](internals.md).
