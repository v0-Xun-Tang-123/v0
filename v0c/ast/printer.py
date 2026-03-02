"""Canonical printer — AST → v0 source text.

Produces deterministic output: same AST always yields identical bytes.
Used for round-trip testing: parse → AST → print → parse → AST must match.
"""

from __future__ import annotations

from v0c.ast.nodes import (
    AndProp,
    ApplyStmt,
    ArrowType,
    AssumeBinder,
    AssumeStmt,
    BinOp,
    BinOpExpr,
    ByCasesStmt,
    CalcBlockStmt,
    CalcInlineStmt,
    CalcLine,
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
    FromImportDecl,
    FunExpr,
    FunParam,
    HaveAssignStmt,
    HaveBlockStmt,
    HaveByStmt,
    HoleStmt,
    IffProp,
    ImpliesProp,
    ImportDecl,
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
    ModuleDecl,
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
    WorldDecl,
)

INDENT = "    "  # 4 spaces, matching grammar convention


def print_file(f: File) -> str:
    """Print a File AST to canonical v0 source."""
    parts: list[str] = []

    if f.world is not None:
        parts.append(_print_world(f.world))

    if f.module is not None:
        parts.append(_print_module(f.module))

    for imp in f.imports:
        parts.append(_print_import(imp))

    for decl in f.decls:
        if isinstance(decl, TheoremDecl):
            parts.append(_print_theorem(decl))
        elif isinstance(decl, DefDecl):
            parts.append(_print_def(decl))

    if not parts:
        return "\n"

    return "\n".join(parts) + "\n"


# ── File-level declarations ──────────────────────────────────────


def _print_world(w: WorldDecl) -> str:
    name = ".".join(w.name)
    if w.alias:
        return f"world {name} as {w.alias}"
    return f"world {name}"


def _print_module(m: ModuleDecl) -> str:
    return f"module {'.'.join(m.name)}"


def _print_import(imp: ImportDecl | FromImportDecl) -> str:
    if isinstance(imp, ImportDecl):
        return f"import {', '.join(imp.names)}"
    return f"from {'.'.join(imp.module)} import {', '.join(imp.names)}"


# ── Declarations ─────────────────────────────────────────────────


def _print_theorem(t: TheoremDecl) -> str:
    kw = "lemma" if t.is_lemma else "theorem"
    params = _print_params(t.params)
    prop = _print_prop(t.prop)
    lines = [f"{kw} {t.name}({params}) -> {prop}:"]
    for stmt in t.proof:
        lines.append(_print_proof_stmt(stmt, 1))
    return "\n".join(lines)


def _print_def(d: DefDecl) -> str:
    params = _print_params(d.params)
    if isinstance(d.body, list):
        # Proof block form
        ret = f" -> {_print_type(d.return_type)}" if d.return_type else ""
        lines = [f"def {d.name}({params}){ret}:"]
        for stmt in d.body:
            lines.append(_print_proof_stmt(stmt, 1))
        return "\n".join(lines)
    # := form
    ret = f" : {_print_type(d.return_type)}" if d.return_type else ""
    return f"definition {d.name}({params}){ret} := {_print_expr(d.body)}"


def _print_params(params: list[Param]) -> str:
    parts = []
    for p in params:
        if p.type is not None:
            parts.append(f"{p.name} : {_print_type_or_prop(p.type)}")
        else:
            parts.append(p.name)
    return ", ".join(parts)


def _print_type_or_prop(tp: TypeExpr | Prop) -> str:
    if isinstance(tp, (TypeName, ArrowType, SetType, ProdType)):
        return _print_type(tp)
    return _print_prop(tp)


# ── Types ────────────────────────────────────────────────────────


def _print_type(t: TypeExpr) -> str:
    if isinstance(t, TypeName):
        return ".".join(t.parts)
    if isinstance(t, ArrowType):
        # Arrow is right-associative: A -> B -> C means A -> (B -> C).
        # Left operand needs parens if it's also an ArrowType.
        lhs = _print_type(t.lhs)
        if isinstance(t.lhs, ArrowType):
            lhs = f"({lhs})"
        return f"{lhs} -> {_print_type(t.rhs)}"
    if isinstance(t, SetType):
        return f"Set[{_print_type(t.elem)}]"
    if isinstance(t, ProdType):
        return f"({_print_type(t.left)}, {_print_type(t.right)})"
    raise ValueError(f"Unknown type: {type(t)}")


# ── Propositions ─────────────────────────────────────────────────


def _print_prop(p: Prop) -> str:
    if isinstance(p, Comparison):
        return f"{_print_expr(p.left)} {p.op.value} {_print_expr(p.right)}"
    if isinstance(p, NotProp):
        return f"not {_print_prop(p.prop)}"
    if isinstance(p, AndProp):
        return " and ".join(_print_prop(c) for c in p.conjuncts)
    if isinstance(p, OrProp):
        return " or ".join(_print_prop(d) for d in p.disjuncts)
    if isinstance(p, ImpliesProp):
        return f"{_print_prop(p.ante)} => {_print_prop(p.cons)}"
    if isinstance(p, IffProp):
        return f"{_print_prop(p.left)} <=> {_print_prop(p.right)}"
    if isinstance(p, ForallProp):
        binders = _print_typed_binders(p.binders)
        return f"forall {binders}, {_print_prop(p.body)}"
    if isinstance(p, ExistsProp):
        binders = _print_typed_binders(p.binders)
        return f"exists {binders}, {_print_prop(p.body)}"
    if isinstance(p, ParenProp):
        return f"({_print_prop(p.inner)})"
    # Expression used as proposition
    return _print_expr(p)


def _print_typed_binders(binders: list[TypedBinder]) -> str:
    parts = []
    for b in binders:
        if b.type is not None:
            parts.append(f"{b.name} : {_print_type(b.type)}")
        else:
            parts.append(b.name)
    return ", ".join(parts)


# ── Expressions ──────────────────────────────────────────────────


_EXPR_PREC = {BinOp.ADD: 1, BinOp.SUB: 1, BinOp.MUL: 2, BinOp.DIV: 2}


def _print_expr(e: Expr) -> str:
    if isinstance(e, NameRef):
        return e.name
    if isinstance(e, DottedNameRef):
        return ".".join(e.parts)
    if isinstance(e, NumberLit):
        return e.value
    if isinstance(e, ThisRef):
        return "this"
    if isinstance(e, CallExpr):
        fn = _print_expr(e.fn)
        if _needs_parens_as_callee(e.fn):
            fn = f"({fn})"
        args = ", ".join(_print_expr(a) for a in e.args)
        return f"{fn}({args})"
    if isinstance(e, FieldAccessExpr):
        obj = _print_expr(e.obj)
        if _needs_parens_as_callee(e.obj):
            obj = f"({obj})"
        return f"{obj}.{e.field}"
    if isinstance(e, BinOpExpr):
        left = _print_expr_prec(e.left, _EXPR_PREC[e.op], side="left")
        right = _print_expr_prec(e.right, _EXPR_PREC[e.op], side="right")
        return f"{left} {e.op.value} {right}"
    if isinstance(e, NegExpr):
        inner = _print_expr(e.expr)
        if isinstance(e.expr, (BinOpExpr, NegExpr)):
            inner = f"({inner})"
        return f"-{inner}"
    if isinstance(e, FunExpr):
        params = " ".join(_print_fun_param(p) for p in e.params)
        return f"fun {params} => {_print_expr(e.body)}"
    if isinstance(e, LambdaExpr):
        return f"lambda {e.param} : {_print_expr(e.body)}"
    if isinstance(e, TypeAscription):
        return f"({_print_expr(e.expr)} : {_print_type(e.type)})"
    raise ValueError(f"Unknown expr: {type(e)}")


def _print_expr_prec(e: Expr, parent_prec: int, side: str) -> str:
    """Print an expression, adding parens if needed for precedence.

    For left-associative operators (all of ours):
    - left operand needs parens if its precedence is LOWER than parent
    - right operand needs parens if its precedence is LOWER OR EQUAL to parent
    """
    text = _print_expr(e)
    if isinstance(e, BinOpExpr):
        child_prec = _EXPR_PREC[e.op]
        if side == "left" and child_prec < parent_prec:
            return f"({text})"
        if side == "right" and child_prec <= parent_prec:
            return f"({text})"
    return text


def _needs_parens_as_callee(e: Expr) -> bool:
    """Non-atomic expressions need parens when used as call function or field object."""
    return isinstance(e, (BinOpExpr, NegExpr, FunExpr, LambdaExpr))


def _print_fun_param(p: FunParam) -> str:
    if p.type is not None:
        return f"({p.name} : {_print_type(p.type)})"
    return p.name


# ── Justification ────────────────────────────────────────────────


def _print_justification(j: Justification) -> str:
    if isinstance(j, JustExact):
        return f"exact {_print_expr(j.term)}"
    if isinstance(j, JustApply):
        return f"apply {_print_expr(j.term)}"
    if isinstance(j, JustRewrite):
        return f"rewrite {_print_expr(j.term)}"
    if isinstance(j, JustTactic):
        return j.tactic
    if isinstance(j, JustExpr):
        return _print_expr(j.term)
    if isinstance(j, JustMulti):
        return "; ".join(_print_justification(s) for s in j.steps)
    raise ValueError(f"Unknown justification: {type(j)}")


# ── Step labels ──────────────────────────────────────────────────


def _print_step_label(step_id: StepId) -> str:
    """Print step label if explicit (not auto-assigned)."""
    if step_id.is_auto:
        return ""
    return f" @{step_id}"


# ── Proof statements ─────────────────────────────────────────────


def _print_proof_stmt(stmt: ProofStmt, depth: int) -> str:
    """Print a proof statement at the given indentation depth."""
    ind = INDENT * depth
    label = _print_step_label(stmt.step_id)

    if isinstance(stmt, AssumeStmt):
        binders = ", ".join(_print_assume_binder(b) for b in stmt.binders)
        return f"{ind}assume {binders}{label}"

    if isinstance(stmt, LetStmt):
        return f"{ind}let {stmt.name} = {_print_expr(stmt.value)}{label}"

    if isinstance(stmt, HaveBlockStmt):
        lines = [f"{ind}have {stmt.name} : {_print_prop(stmt.prop)}:{label}"]
        for s in stmt.proof:
            lines.append(_print_proof_stmt(s, depth + 1))
        return "\n".join(lines)

    if isinstance(stmt, HaveByStmt):
        just = _print_justification(stmt.justification)
        return f"{ind}have {stmt.name} : {_print_prop(stmt.prop)} by {just}{label}"

    if isinstance(stmt, HaveAssignStmt):
        return f"{ind}have {stmt.name} := {_print_expr(stmt.value)}{label}"

    if isinstance(stmt, ShowBlockStmt):
        lines = [f"{ind}show {_print_prop(stmt.prop)}:{label}"]
        for s in stmt.proof:
            lines.append(_print_proof_stmt(s, depth + 1))
        return "\n".join(lines)

    if isinstance(stmt, ShowByStmt):
        just = _print_justification(stmt.justification)
        return f"{ind}show {_print_prop(stmt.prop)} by {just}{label}"

    if isinstance(stmt, ShowSingleStmt):
        return f"{ind}show {_print_prop(stmt.prop)}{label}"

    if isinstance(stmt, SufficesNamedStmt):
        lines = [f"{ind}suffices {stmt.name} : {_print_prop(stmt.prop)}:{label}"]
        for s in stmt.proof:
            lines.append(_print_proof_stmt(s, depth + 1))
        return "\n".join(lines)

    if isinstance(stmt, SufficesAnonStmt):
        lines = [f"{ind}suffices {_print_prop(stmt.prop)}:{label}"]
        for s in stmt.proof:
            lines.append(_print_proof_stmt(s, depth + 1))
        return "\n".join(lines)

    if isinstance(stmt, ApplyStmt):
        return f"{ind}apply {_print_expr(stmt.term)}{label}"

    if isinstance(stmt, ExactStmt):
        return f"{ind}exact {_print_expr(stmt.term)}{label}"

    if isinstance(stmt, UseStmt):
        return f"{ind}use {_print_expr(stmt.witness)}{label}"

    if isinstance(stmt, ConstructorStmt):
        return f"{ind}constructor{label}"

    if isinstance(stmt, RewriteStmt):
        target = f" at {', '.join(stmt.target)}" if stmt.target else ""
        if len(stmt.terms) == 1:
            return f"{ind}rewrite {_print_expr(stmt.terms[0])}{target}{label}"
        terms = ", ".join(_print_expr(t) for t in stmt.terms)
        return f"{ind}rewrite [{terms}]{target}{label}"

    if isinstance(stmt, CasesDestructStmt):
        binders = ", ".join(stmt.binders)
        lines = [f"{ind}cases {_print_expr(stmt.scrutinee)} as ({binders}):{label}"]
        for s in stmt.proof:
            lines.append(_print_proof_stmt(s, depth + 1))
        return "\n".join(lines)

    if isinstance(stmt, CasesBranchStmt):
        lines = [f"{ind}cases {_print_expr(stmt.scrutinee)}:{label}"]
        for branch in stmt.branches:
            lines.append(_print_case_branch(branch, depth + 1))
        return "\n".join(lines)

    if isinstance(stmt, ByCasesStmt):
        lines = [f"{ind}by_cases {stmt.name} : {_print_prop(stmt.prop)}:{label}"]
        for s in stmt.then_proof:
            lines.append(_print_proof_stmt(s, depth + 1))
        if stmt.else_proof is not None:
            lines.append(f"{ind}else:")
            for s in stmt.else_proof:
                lines.append(_print_proof_stmt(s, depth + 1))
        return "\n".join(lines)

    if isinstance(stmt, InductionStmt):
        lines = [f"{ind}induction {_print_expr(stmt.scrutinee)}:{label}"]
        for branch in stmt.branches:
            lines.append(_print_case_branch(branch, depth + 1))
        return "\n".join(lines)

    if isinstance(stmt, CalcBlockStmt):
        lines = [f"{ind}calc:{label}"]
        lines.append(f"{INDENT * (depth + 1)}{_print_expr(stmt.initial)}")
        for line in stmt.lines:
            lines.append(_print_calc_line(line, depth + 1))
        return "\n".join(lines)

    if isinstance(stmt, CalcInlineStmt):
        lines = [f"{ind}calc {_print_expr(stmt.initial)}{label}"]
        for line in stmt.lines:
            lines.append(_print_calc_line(line, depth + 1))
        return "\n".join(lines)

    if isinstance(stmt, ObtainStmt):
        binders = ", ".join(stmt.binders)
        return f"{ind}obtain {binders} from {_print_expr(stmt.source)}{label}"

    if isinstance(stmt, TacticStmt):
        return f"{ind}{stmt.tactic}{label}"

    if isinstance(stmt, HoleStmt):
        if stmt.name is not None:
            if stmt.message:
                return f'{ind}hole {stmt.name} : "{stmt.message}"{label}'
            return f"{ind}hole {stmt.name}{label}"
        if stmt.message:
            return f'{ind}gap{label} "{stmt.message}"'
        return f"{ind}gap{label}"

    if isinstance(stmt, LeanEscapeStmt):
        return f"{ind}lean {{ {stmt.code} }}{label}"

    raise ValueError(f"Unknown proof statement: {type(stmt)}")


def _print_assume_binder(b: AssumeBinder) -> str:
    if b.prop is not None:
        return f"{b.name} : {_print_prop(b.prop)}"
    return b.name


def _print_case_branch(b: CaseBranch, depth: int) -> str:
    ind = INDENT * depth
    if b.binders:
        binders = ", ".join(b.binders)
        lines = [f"{ind}case {b.name}({binders}):"]
    else:
        lines = [f"{ind}case {b.name}:"]
    for s in b.proof:
        lines.append(_print_proof_stmt(s, depth + 1))
    return "\n".join(lines)


def _print_calc_line(line: CalcLine, depth: int) -> str:
    ind = INDENT * depth
    just = _print_justification(line.justification)
    label = _print_step_label(line.step_id)
    return f"{ind}{line.op.value} {_print_expr(line.rhs)} by {just}{label}"
