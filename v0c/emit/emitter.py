"""Lean 4 emitter — AST → Lean source text + source map.

Pure pretty-printer. Does not call Lean or any external tool.
Deterministic: same AST always produces identical output.
"""

from __future__ import annotations

import threading
from contextvars import ContextVar  # noqa: TC003 — used at module level
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from v0c.domain import DomainManifest

from v0c.ast.nodes import (
    AndProp,
    ApplyStmt,
    ArrowType,
    AssumeStmt,
    BinOp,
    BinOpExpr,
    ByCasesStmt,
    CalcBlockStmt,
    CalcInlineStmt,
    CallExpr,
    CaseBranch,
    CasesBranchStmt,
    CasesDestructStmt,
    Comparison,
    ConstructorStmt,
    DefDecl,
    DottedNameRef,
    ExactStmt,
    ExistsProp,
    Expr,
    FieldAccessExpr,
    File,
    ForallProp,
    FunExpr,
    FunParam,
    HaveAssignStmt,
    HaveBlockStmt,
    HaveByStmt,
    HoleStmt,
    IffProp,
    ImpliesProp,
    InductionStmt,
    JustApply,
    JustExact,
    JustExpr,
    Justification,
    JustMulti,
    JustRewrite,
    JustTactic,
    LambdaExpr,
    LeanEscapeStmt,
    LetStmt,
    NameRef,
    NegExpr,
    NotProp,
    NumberLit,
    ObtainStmt,
    OrProp,
    Param,
    ParenProp,
    ProdType,
    ProofStmt,
    Prop,
    RewriteStmt,
    SetType,
    ShowBlockStmt,
    ShowByStmt,
    ShowSingleStmt,
    SourceSpan,
    StepId,
    SufficesAnonStmt,
    SufficesNamedStmt,
    TacticStmt,
    TheoremDecl,
    ThisRef,
    TypeAscription,
    TypedBinder,
    TypeExpr,
    TypeName,
    UseStmt,
)

# ── Public API ──────────────────────────────────────────────────


@dataclass
class SourceMapEntry:
    """One entry mapping a Lean line to a v0 step."""

    lean_line: int  # 1-indexed
    step_id: str
    v0_span: SourceSpan
    kind: str = ""  # "lean_escape" for lean { } blocks


@dataclass
class EmitResult:
    """Output of the Lean emitter."""

    lean_source: str
    source_map: list[SourceMapEntry]
    unresolved_names: frozenset[str] = field(default_factory=frozenset)


# ── Emit context (domain name resolution) ─────────────────────


@dataclass
class _EmitContext:
    """Per-emission context for domain name resolution."""

    domain: DomainManifest | None = None
    world_prefix: str | None = None
    unresolved: list[str] = field(default_factory=list)


_ctx_var: ContextVar[_EmitContext] = ContextVar("_ctx_var")


def _ctx() -> _EmitContext:
    return _ctx_var.get()


def _resolve_domain_parts(parts: list[str]) -> str:
    """Resolve a dotted name, stripping world prefix when domain is active.

    When a world declaration (e.g. ``world RA``) is present and a domain
    manifest is loaded, names prefixed with the world name get the prefix
    stripped.  The bare name is then looked up in the manifest:

    * **abbrev / bridge** → emit the v0_name (resolved via ``open Analysis101``)
    * **direct** → emit the lean_target directly
    * **not found** → emit bare name, track as unresolved
    """
    domain = _ctx().domain
    if domain is None or _ctx().world_prefix is None:
        return ".".join(parts)
    if len(parts) >= 2 and parts[0] == _ctx().world_prefix:
        bare = ".".join(parts[1:])
        entry = domain.lookup(bare)
        if entry is not None:
            if entry.mapping == "direct":
                return entry.lean_target
            return entry.v0_name
        _ctx().unresolved.append(bare)
        return bare
    return ".".join(parts)


_bridge_modules_cache: list[str] | None = None
_bridge_modules_lock = threading.Lock()


def _discover_bridge_modules() -> list[str]:
    """Scan V0/Bridge/*.lean and return sorted module names.

    Cached after first call. Adding a new bridge .lean file is enough
    to get it imported — no need to update the emitter.
    """
    global _bridge_modules_cache  # noqa: PLW0603
    if _bridge_modules_cache is not None:
        return _bridge_modules_cache
    with _bridge_modules_lock:
        if _bridge_modules_cache is not None:
            return _bridge_modules_cache
        from pathlib import Path

        bridge_dir = Path(__file__).parent.parent.parent / "lean" / "V0" / "Bridge"
        if not bridge_dir.is_dir():
            _bridge_modules_cache = []
        else:
            _bridge_modules_cache = sorted(p.stem for p in bridge_dir.glob("*.lean"))
        return _bridge_modules_cache


def _reset_bridge_modules_cache() -> None:
    """Clear the bridge modules cache. For test isolation only."""
    global _bridge_modules_cache  # noqa: PLW0603
    _bridge_modules_cache = None


def emit(ast: File, *, domain: DomainManifest | None = None) -> EmitResult:
    """Emit Lean 4 source from a v0 AST.

    Args:
        ast: Parsed v0 AST.
        domain: Optional DomainManifest for name resolution (Phase 5).
    """
    world_prefix = None
    if ast.world is not None:
        # Use alias (e.g. "RA" from "world abbott.analysis as RA")
        # since expressions reference domain names via the alias.
        if ast.world.alias:
            world_prefix = ast.world.alias
        elif ast.world.name:
            world_prefix = ast.world.name[0]
    token = _ctx_var.set(_EmitContext(domain=domain, world_prefix=world_prefix))

    try:
        buf = _EmitBuffer()
        _emit_file(buf, ast)
        source = buf.text()

        # Prepend imports (built bottom-up, then joined)
        preamble_lines: list[str] = []

        # Domain imports: when a world declaration is present and domain is loaded
        has_world = ast.world is not None
        if has_world and domain is not None:
            # Domain library + bridge lemmas. Bridge files transitively import
            # selective Mathlib modules; Analysis101 adds Integration (no bridge yet).
            preamble_lines.append("import V0.Analysis101")
            for mod in _discover_bridge_modules():
                preamble_lines.append(f"import V0.Bridge.{mod}")
            preamble_lines.append("open Analysis101")

        # GapTactic import if any HoleStmt was emitted
        if buf.has_holes:
            preamble_lines.append("import V0.GapTactic")

        if preamble_lines:
            preamble = "\n".join(preamble_lines) + "\n\n"
            source = preamble + source
            shift = preamble.count("\n")
            for entry in buf.source_map:
                entry.lean_line += shift

        return EmitResult(
            lean_source=source,
            source_map=buf.source_map,
            unresolved_names=frozenset(_ctx().unresolved),
        )
    finally:
        _ctx_var.reset(token)


# ── Emit buffer ─────────────────────────────────────────────────


class _EmitBuffer:
    """Accumulates Lean output lines and source map entries."""

    def __init__(self) -> None:
        self._lines: list[str] = []
        self.source_map: list[SourceMapEntry] = []
        self.has_holes: bool = False

    @property
    def current_line(self) -> int:
        """Next line number (1-indexed)."""
        return len(self._lines) + 1

    def line(self, text: str) -> None:
        """Append a line."""
        self._lines.append(text)

    def step_line(self, text: str, step_id: StepId, span: SourceSpan, *, kind: str = "") -> None:
        """Append a line with a step marker comment and source map entry.

        If text contains newlines, each physical line gets its own source map
        entry (same step_id). The marker comment goes on the last line.
        """
        marker = f"-- v0:{step_id}"
        physical_lines = text.split("\n")
        for i, pline in enumerate(physical_lines):
            if i == len(physical_lines) - 1:
                self._lines.append(f"{pline} {marker}")
            else:
                self._lines.append(pline)
            self.source_map.append(
                SourceMapEntry(
                    lean_line=len(self._lines),
                    step_id=str(step_id),
                    v0_span=span,
                    kind=kind,
                )
            )

    def blank(self) -> None:
        """Append a blank line."""
        self._lines.append("")

    def text(self) -> str:
        """Return the accumulated Lean source."""
        return "\n".join(self._lines) + "\n"


# ── File-level emission ─────────────────────────────────────────


def _emit_file(buf: _EmitBuffer, f: File) -> None:
    # Wrap in namespace if module declaration present (prevents name collisions)
    ns = None
    if f.module is not None:
        ns = ".".join(f.module.name)
        buf.line(f"namespace {ns}")
        buf.blank()

    for decl in f.decls:
        if isinstance(decl, TheoremDecl):
            _emit_theorem(buf, decl)
        elif isinstance(decl, DefDecl):
            _emit_def(buf, decl)

    if ns is not None:
        buf.blank()
        buf.line(f"end {ns}")


def _emit_theorem(buf: _EmitBuffer, t: TheoremDecl) -> None:
    kw = "lemma" if t.is_lemma else "theorem"
    params = _emit_params(t.params)
    prop = _emit_prop(t.prop)
    buf.line(f"{kw} {t.name} {params}: {prop} := by")
    for stmt in t.proof:
        _emit_proof_stmt(buf, stmt, depth=1)


def _emit_def(buf: _EmitBuffer, d: DefDecl) -> None:
    params = _emit_params(d.params)
    if isinstance(d.body, list):
        ret = f" : {_emit_type(d.return_type)}" if d.return_type else ""
        buf.line(f"def {d.name} {params}{ret} := by")
        for stmt in d.body:
            _emit_proof_stmt(buf, stmt, depth=1)
    else:
        ret = f" : {_emit_type(d.return_type)}" if d.return_type else ""
        buf.line(f"def {d.name} {params}{ret} := {_emit_expr(d.body)}")


def _emit_params(params: list[Param]) -> str:
    """Emit params in Lean style: (a : T) (b : U)."""
    parts = []
    for p in params:
        if p.type is not None:
            parts.append(f"({p.name} : {_emit_type_or_prop(p.type)})")
        else:
            parts.append(f"({p.name})")
    return " ".join(parts)


# ── Proof statements ────────────────────────────────────────────

INDENT = "  "  # 2 spaces for Lean
_MAX_EMIT_DEPTH = 50  # Guard against stack overflow on deeply nested proofs


def _emit_proof_stmt(buf: _EmitBuffer, stmt: ProofStmt, depth: int) -> None:
    if depth > _MAX_EMIT_DEPTH:
        raise ValueError(
            f"Proof nesting exceeds {_MAX_EMIT_DEPTH} levels at step {stmt.step_id}. "
            "Consider restructuring into smaller lemmas."
        )
    ind = INDENT * depth

    if isinstance(stmt, ExactStmt):
        buf.step_line(f"{ind}exact {_emit_expr(stmt.term)}", stmt.step_id, stmt.span)

    elif isinstance(stmt, ApplyStmt):
        buf.step_line(f"{ind}apply {_emit_expr(stmt.term)}", stmt.step_id, stmt.span)

    elif isinstance(stmt, AssumeStmt):
        parts = []
        for b in stmt.binders:
            if b.prop is not None:
                parts.append(f"({b.name} : {_emit_prop(b.prop)})")
            else:
                parts.append(b.name)
        buf.step_line(f"{ind}intro {' '.join(parts)}", stmt.step_id, stmt.span)

    elif isinstance(stmt, HaveByStmt):
        just = _emit_justification(stmt.justification)
        buf.step_line(
            f"{ind}have {stmt.name} : {_emit_prop(stmt.prop)} := by {just}",
            stmt.step_id,
            stmt.span,
        )

    elif isinstance(stmt, LetStmt):
        buf.step_line(
            f"{ind}let {stmt.name} := {_emit_expr(stmt.value)}",
            stmt.step_id,
            stmt.span,
        )

    elif isinstance(stmt, HaveBlockStmt):
        buf.step_line(
            f"{ind}have {stmt.name} : {_emit_prop(stmt.prop)} := by",
            stmt.step_id,
            stmt.span,
        )
        for s in stmt.proof:
            _emit_proof_stmt(buf, s, depth + 1)

    elif isinstance(stmt, HaveAssignStmt):
        buf.step_line(
            f"{ind}have {stmt.name} := {_emit_expr(stmt.value)}",
            stmt.step_id,
            stmt.span,
        )

    elif isinstance(stmt, ShowBlockStmt):
        buf.step_line(
            f"{ind}show {_emit_prop(stmt.prop)}",
            stmt.step_id,
            stmt.span,
        )
        for s in stmt.proof:
            _emit_proof_stmt(buf, s, depth)

    elif isinstance(stmt, ShowByStmt):
        just = _emit_justification(stmt.justification)
        buf.step_line(
            f"{ind}show {_emit_prop(stmt.prop)} by {just}",
            stmt.step_id,
            stmt.span,
        )

    elif isinstance(stmt, ShowSingleStmt):
        buf.step_line(
            f"{ind}show {_emit_prop(stmt.prop)}",
            stmt.step_id,
            stmt.span,
        )

    elif isinstance(stmt, SufficesNamedStmt):
        buf.step_line(
            f"{ind}suffices {stmt.name} : {_emit_prop(stmt.prop)} by",
            stmt.step_id,
            stmt.span,
        )
        for s in stmt.proof:
            _emit_proof_stmt(buf, s, depth + 1)

    elif isinstance(stmt, SufficesAnonStmt):
        buf.step_line(
            f"{ind}suffices {_emit_prop(stmt.prop)} by",
            stmt.step_id,
            stmt.span,
        )
        for s in stmt.proof:
            _emit_proof_stmt(buf, s, depth + 1)

    elif isinstance(stmt, ConstructorStmt):
        buf.step_line(f"{ind}constructor", stmt.step_id, stmt.span)

    elif isinstance(stmt, UseStmt):
        buf.step_line(
            f"{ind}use {_emit_expr(stmt.witness)}",
            stmt.step_id,
            stmt.span,
        )

    elif isinstance(stmt, RewriteStmt):
        terms = ", ".join(_emit_expr(t) for t in stmt.terms)
        target = f" at {' '.join(stmt.target)}" if stmt.target else ""
        buf.step_line(f"{ind}rw [{terms}]{target}", stmt.step_id, stmt.span)

    elif isinstance(stmt, CasesDestructStmt):
        binders = ", ".join(stmt.binders)
        buf.step_line(
            f"{ind}rcases {_emit_expr(stmt.scrutinee)} with \u27e8{binders}\u27e9",
            stmt.step_id,
            stmt.span,
        )
        # Body at same depth — rcases doesn't create a nested block in Lean
        for s in stmt.proof:
            _emit_proof_stmt(buf, s, depth)

    elif isinstance(stmt, CasesBranchStmt):
        buf.step_line(
            f"{ind}cases {_emit_expr(stmt.scrutinee)} with",
            stmt.step_id,
            stmt.span,
        )
        for branch in stmt.branches:
            _emit_case_branch(buf, branch, depth)

    elif isinstance(stmt, ByCasesStmt):
        buf.step_line(
            f"{ind}by_cases {stmt.name} : {_emit_prop(stmt.prop)}",
            stmt.step_id,
            stmt.span,
        )
        # then branch
        buf.line(f"{ind}\u00b7")
        for s in stmt.then_proof:
            _emit_proof_stmt(buf, s, depth + 1)
        # else branch — auto-close with sorry if missing (S61 fix)
        buf.line(f"{ind}\u00b7")
        if stmt.else_proof is not None:
            for s in stmt.else_proof:
                _emit_proof_stmt(buf, s, depth + 1)
        else:
            buf.line(f"{INDENT * (depth + 1)}sorry")

    elif isinstance(stmt, InductionStmt):
        buf.step_line(
            f"{ind}induction {_emit_expr(stmt.scrutinee)} with",
            stmt.step_id,
            stmt.span,
        )
        for branch in stmt.branches:
            _emit_case_branch(buf, branch, depth)

    elif isinstance(stmt, (CalcBlockStmt, CalcInlineStmt)):
        _emit_calc(buf, stmt, depth)

    elif isinstance(stmt, ObtainStmt):
        binders = ", ".join(stmt.binders)
        buf.step_line(
            f"{ind}obtain \u27e8{binders}\u27e9 := {_emit_expr(stmt.source)}",
            stmt.step_id,
            stmt.span,
        )

    elif isinstance(stmt, TacticStmt):
        buf.step_line(f"{ind}{stmt.tactic}", stmt.step_id, stmt.span)

    elif isinstance(stmt, HoleStmt):
        buf.has_holes = True
        buf.step_line(f'{ind}v0_gap "{stmt.step_id}"; sorry', stmt.step_id, stmt.span)

    elif isinstance(stmt, LeanEscapeStmt):
        # Pass through raw Lean code
        buf.step_line(f"{ind}{stmt.code.strip()}", stmt.step_id, stmt.span, kind="lean_escape")

    else:
        raise ValueError(f"Unknown proof statement: {type(stmt)}")


def _emit_case_branch(buf: _EmitBuffer, branch: CaseBranch, depth: int) -> None:
    ind = INDENT * depth
    if branch.binders:
        binders = " ".join(branch.binders)
        buf.line(f"{ind}| {branch.name} {binders} =>")
    else:
        buf.line(f"{ind}| {branch.name} =>")
    for s in branch.proof:
        _emit_proof_stmt(buf, s, depth + 1)


def _emit_calc(
    buf: _EmitBuffer,
    stmt: CalcBlockStmt | CalcInlineStmt,
    depth: int,
) -> None:
    ind = INDENT * depth
    buf.step_line(f"{ind}calc", stmt.step_id, stmt.span)
    # First line: initial expr rel rhs := by just
    if stmt.lines:
        first = stmt.lines[0]
        buf.step_line(
            f"{ind}  {_emit_expr(stmt.initial)} {first.op.value} "
            f"{_emit_expr(first.rhs)} := by {_emit_justification(first.justification)}",
            first.step_id,
            first.span,
        )
        for line in stmt.lines[1:]:
            buf.step_line(
                f"{ind}  _ {line.op.value} {_emit_expr(line.rhs)} "
                f":= by {_emit_justification(line.justification)}",
                line.step_id,
                line.span,
            )


# ── Justification emission ──────────────────────────────────────


def _emit_justification(j: Justification) -> str:
    if isinstance(j, JustExact):
        return f"exact {_emit_expr(j.term)}"
    if isinstance(j, JustApply):
        return f"apply {_emit_expr(j.term)}"
    if isinstance(j, JustRewrite):
        return f"rw [{_emit_expr(j.term)}]"
    if isinstance(j, JustTactic):
        return j.tactic
    if isinstance(j, JustExpr):
        return _emit_expr(j.term)
    if isinstance(j, JustMulti):
        return " <;> ".join(_emit_justification(s) for s in j.steps)
    raise ValueError(f"Unknown justification: {type(j)}")


# ── Expression emission ─────────────────────────────────────────


_BINOP_PREC = {BinOp.ADD: 65, BinOp.SUB: 65, BinOp.MUL: 70, BinOp.DIV: 70}


def _emit_binop_child(child: Expr, parent_op: BinOp, *, left_side: bool) -> str:
    """Parenthesize a BinOp child when precedence requires it.

    Lean 4 precedence: ``*``/``/`` = 70, ``+``/``-`` = 65.
    Left-associative: ``a - b - c`` = ``(a - b) - c`` so left child at
    same precedence needs no parens; right child at same precedence does
    for ``-`` and ``/`` (non-commutative).
    """
    s = _emit_expr(child)
    if not isinstance(child, BinOpExpr):
        return s
    child_prec = _BINOP_PREC[child.op]
    parent_prec = _BINOP_PREC[parent_op]
    if child_prec < parent_prec:
        return f"({s})"
    if not left_side and child_prec == parent_prec and parent_op in (BinOp.SUB, BinOp.DIV):
        return f"({s})"
    return s


def _emit_expr(e: Expr) -> str:
    if isinstance(e, NameRef):
        return e.name
    if isinstance(e, DottedNameRef):
        return _resolve_domain_parts(e.parts)
    if isinstance(e, NumberLit):
        return e.value
    if isinstance(e, ThisRef):
        return "this"
    if isinstance(e, CallExpr):
        fn = _emit_expr(e.fn)
        parts = []
        for a in e.args:
            s = _emit_expr(a)
            needs_parens = isinstance(a, (BinOpExpr, NegExpr, FunExpr, LambdaExpr, CallExpr))
            parts.append(f"({s})" if needs_parens else s)
        args = " ".join(parts)
        return f"{fn} {args}" if args else fn
    if isinstance(e, FieldAccessExpr):
        # RA.foo → resolve via domain manifest when world prefix matches
        domain = _ctx().domain
        if (
            domain is not None
            and _ctx().world_prefix is not None
            and isinstance(e.obj, NameRef)
            and e.obj.name == _ctx().world_prefix
        ):
            entry = domain.lookup(e.field)
            if entry is not None:
                if entry.mapping == "direct":
                    return entry.lean_target
                return entry.v0_name
            _ctx().unresolved.append(e.field)
            return e.field
        return f"{_emit_expr(e.obj)}.{e.field}"
    if isinstance(e, BinOpExpr):
        left = _emit_binop_child(e.left, e.op, left_side=True)
        right = _emit_binop_child(e.right, e.op, left_side=False)
        return f"{left} {e.op.value} {right}"
    if isinstance(e, NegExpr):
        return f"-{_emit_expr(e.expr)}"
    if isinstance(e, FunExpr):
        params = " ".join(_emit_fun_param(p) for p in e.params)
        return f"fun {params} => {_emit_expr(e.body)}"
    if isinstance(e, LambdaExpr):
        return f"fun {e.param} => {_emit_expr(e.body)}"
    if isinstance(e, TypeAscription):
        return f"({_emit_expr(e.expr)} : {_emit_type(e.type)})"
    raise ValueError(f"Unknown expr: {type(e)}")


def _emit_fun_param(p: FunParam) -> str:
    if p.type is not None:
        return f"({p.name} : {_emit_type(p.type)})"
    return p.name


# ── Type emission ───────────────────────────────────────────────


def _emit_type(t: TypeExpr) -> str:
    if isinstance(t, TypeName):
        return _resolve_domain_parts(t.parts)
    if isinstance(t, ArrowType):
        return f"{_emit_type(t.lhs)} \u2192 {_emit_type(t.rhs)}"
    if isinstance(t, SetType):
        return f"Set {_emit_type(t.elem)}"
    if isinstance(t, ProdType):
        return f"{_emit_type(t.left)} \u00d7 {_emit_type(t.right)}"
    raise ValueError(f"Unknown type: {type(t)}")


# ── Proposition emission ────────────────────────────────────────


def _emit_prop(p: Prop) -> str:
    if isinstance(p, Comparison):
        return f"{_emit_expr(p.left)} {p.op.value} {_emit_expr(p.right)}"
    if isinstance(p, NotProp):
        return f"\u00ac{_emit_prop(p.prop)}"
    if isinstance(p, AndProp):
        return " \u2227 ".join(_emit_prop(c) for c in p.conjuncts)
    if isinstance(p, OrProp):
        return " \u2228 ".join(_emit_prop(d) for d in p.disjuncts)
    if isinstance(p, ImpliesProp):
        return f"{_emit_prop(p.ante)} \u2192 {_emit_prop(p.cons)}"
    if isinstance(p, IffProp):
        return f"{_emit_prop(p.left)} \u2194 {_emit_prop(p.right)}"
    if isinstance(p, ForallProp):
        binders = _emit_typed_binders(p.binders)
        return f"\u2200 {binders}, {_emit_prop(p.body)}"
    if isinstance(p, ExistsProp):
        binders = _emit_typed_binders(p.binders)
        return f"\u2203 {binders}, {_emit_prop(p.body)}"
    if isinstance(p, ParenProp):
        return f"({_emit_prop(p.inner)})"
    # Expression used as proposition
    return _emit_expr(p)


def _emit_typed_binders(binders: list[TypedBinder]) -> str:
    parts = []
    for b in binders:
        if b.type is not None:
            parts.append(f"{b.name} : {_emit_type(b.type)}")
        else:
            parts.append(b.name)
    return ", ".join(parts)


def _emit_type_or_prop(tp: TypeExpr | Prop) -> str:
    if isinstance(tp, (TypeName, ArrowType, SetType, ProdType)):
        return _emit_type(tp)
    return _emit_prop(tp)
