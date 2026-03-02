# What's Next

v0 has 21 verified proofs from one textbook. The next step is many more, from many textbooks.

## The method

We take theorems from published mathematics textbooks, write them in v0, and compile them to Lean 4. Every theorem that fails to compile reveals a design problem — a missing construct, an awkward encoding, a domain library gap. Every theorem that compiles confirms the design holds.

This is how v0 stops being a version-zero and starts being a v-naught: not by redesigning the language in the abstract, but by running it against real mathematics until the rough edges are gone.

## The textbooks

The following is not a fixed plan — it is a list of examples of books we want to try v0 on. Each tier increases mathematical depth while exercising a different part of the system. The progression is not random — each tier requires structures that the previous tier did not need.

### Tier 1 — Foundations

These books test whether v0's compiler and domain library hold when extended beyond real analysis.

| Book | Tests |
|------|-------|
| Abbott, *Understanding Analysis* | In progress. 19 theorems, 21 proofs verified so far. The baseline. |
| Rudin, *Principles of Mathematical Analysis* | Metric spaces, compactness, equicontinuity. Harder analysis than Abbott. |
| Axler, *Linear Algebra Done Right* | Vector spaces, subspaces, linear maps. First algebraic structures beyond R. |
| Halmos, *Finite-Dimensional Vector Spaces* | Abstract vector spaces, spectral theory. Coordinate-free linear algebra. |

### Tier 2 — Algebra and arithmetic

New domain libraries: groups, rings, fields, modules. These require Mathlib instances that must be pre-wired in bridge files before the first theorem compiles.

| Book | Tests |
|------|-------|
| Artin, *Algebra* | Groups, rings, fields, Galois theory. The core algebraic vocabulary. |
| Dummit & Foote, *Abstract Algebra* | Comprehensive group, ring, and field theory. Tests breadth of algebraic coverage. |
| Serre, *A Course in Arithmetic* | Quadratic forms, p-adic numbers, Dirichlet series, modular forms. Where number theory meets analysis. |
| Ireland & Rosen, *A Classical Introduction to Modern Number Theory* | Quadratic reciprocity, Gauss sums, arithmetic functions. Classical number-theoretic methods. |

### Tier 3 — Graduate depth

Each book stresses something different. Algebraic geometry needs abstract categorical constructions. Representation theory will require type class support that v0 does not yet have — this tier tests whether the compiler can be extended to cover it. Algebraic number theory needs deep Mathlib dependencies. Elliptic curves sit at the intersection of algebra, geometry, and arithmetic.

| Book | Tests |
|------|-------|
| Atiyah & Macdonald, *Introduction to Commutative Algebra* | Localization, completion, dimension theory. The algebraic foundations for geometry. |
| Hartshorne, *Algebraic Geometry* | Schemes, sheaves, cohomology. Tests v0's reach into abstract categorical constructions. |
| Fulton & Harris, *Representation Theory: A First Course* | Representations of finite groups and Lie algebras. How groups act on vector spaces. |
| Serre, *Linear Representations of Finite Groups* | Character theory, induced representations. The machinery for relating group actions to their invariants. |
| Silverman, *The Arithmetic of Elliptic Curves* | Elliptic curves over number fields, rational points, heights, descent. Where algebra meets geometry meets arithmetic. |
| Neukirch, *Algebraic Number Theory* | Rings of integers, valuations, local fields, class field theory. Deep algebraic structures with heavy Mathlib dependencies. |

### Tier 4 — Cross-domain

These books formalize connections between the domains above. A single proof here may use vocabulary from two or three earlier tiers.

| Book | Tests |
|------|-------|
| Diamond & Shurman, *A First Course in Modular Forms* | Modular forms, Hecke operators, modular curves. Connects analysis, algebra, and arithmetic in a single argument. |
| Bump, *Automorphic Forms and Representations* | Automorphic forms on GL(2), L-functions, representation-theoretic methods. Proofs mix vocabulary from every earlier tier. |
| Scholze & Weinstein, *Berkeley Lectures on p-adic Geometry* | Perfectoid spaces, adic spaces, diamonds. The frontier of arithmetic geometry. |

## What this tests

The tiers are ordered by dependency. Tier 4 theorems invoke definitions from Tiers 1–3. A single proof in Diamond & Shurman may use analysis (Fourier expansions), algebra (group actions), and number theory (congruence subgroups) in the same argument. If v0 can express that readably — each domain library providing its vocabulary, the proof reading top-to-bottom — then the domain library architecture scales to multi-domain arguments.

If it can't, we'll know exactly where it breaks.
