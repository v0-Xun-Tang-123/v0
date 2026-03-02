"""AST node definitions for v0.

Every node carries a SourceSpan. Every proof statement carries a step_id.
Step IDs are either explicit (@label in source) or auto-assigned by the builder.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Union

# ── Source spans ─────────────────────────────────────────────────


@dataclass(frozen=True)
class SourceSpan:
    """Source location for an AST node."""

    start_line: int  # 1-indexed
    start_col: int  # 0-indexed
    end_line: int  # 1-indexed
    end_col: int  # 0-indexed

    @staticmethod
    def unknown() -> SourceSpan:
        return SourceSpan(0, 0, 0, 0)


# ── Step IDs ─────────────────────────────────────────────────────


@dataclass(frozen=True)
class StepId:
    """Identifier for a proof step. Used in error mapping and gap reports."""

    parts: tuple[str, ...]  # e.g. ("T7", "1") or ("T7", "calc", "2")
    is_auto: bool = False  # True if auto-assigned by builder

    def __str__(self) -> str:
        return ".".join(self.parts)

    @staticmethod
    def from_label(label: str) -> StepId:
        return StepId(tuple(label.split(".")))

    @staticmethod
    def auto(theorem_name: str, index: int) -> StepId:
        return StepId((theorem_name, str(index)), is_auto=True)


# ── Enums ────────────────────────────────────────────────────────


class CompOp(Enum):
    EQ = "="
    LT = "<"
    LE = "<="
    GT = ">"
    GE = ">="


class BinOp(Enum):
    ADD = "+"
    SUB = "-"
    MUL = "*"
    DIV = "/"


# ── Expressions ──────────────────────────────────────────────────


@dataclass
class NameRef:
    name: str
    span: SourceSpan


@dataclass
class DottedNameRef:
    parts: list[str]
    span: SourceSpan

    @property
    def text(self) -> str:
        return ".".join(self.parts)


@dataclass
class NumberLit:
    value: str  # preserve lexical form
    span: SourceSpan


@dataclass
class FunExpr:
    params: list[FunParam]
    body: Expr
    span: SourceSpan


@dataclass
class FunParam:
    name: str
    type: TypeExpr | None
    span: SourceSpan


@dataclass
class LambdaExpr:
    param: str
    body: Expr
    span: SourceSpan


@dataclass
class CallExpr:
    fn: Expr
    args: list[Expr]
    span: SourceSpan


@dataclass
class FieldAccessExpr:
    obj: Expr
    field: str
    span: SourceSpan


@dataclass
class BinOpExpr:
    left: Expr
    op: BinOp
    right: Expr
    span: SourceSpan


@dataclass
class NegExpr:
    expr: Expr
    span: SourceSpan


@dataclass
class TypeAscription:
    expr: Expr
    type: TypeExpr
    span: SourceSpan


@dataclass
class ThisRef:
    span: SourceSpan


Expr = Union[
    NameRef,
    DottedNameRef,
    NumberLit,
    FunExpr,
    LambdaExpr,
    CallExpr,
    FieldAccessExpr,
    BinOpExpr,
    NegExpr,
    TypeAscription,
    ThisRef,
]


# ── Types ────────────────────────────────────────────────────────


@dataclass
class TypeName:
    parts: list[str]  # dotted name
    span: SourceSpan

    @property
    def text(self) -> str:
        return ".".join(self.parts)


@dataclass
class ArrowType:
    lhs: TypeExpr
    rhs: TypeExpr
    span: SourceSpan


@dataclass
class SetType:
    elem: TypeExpr
    span: SourceSpan


@dataclass
class ProdType:
    left: TypeExpr
    right: TypeExpr
    span: SourceSpan


TypeExpr = Union[TypeName, ArrowType, SetType, ProdType]


# ── Propositions ─────────────────────────────────────────────────


@dataclass
class Comparison:
    left: Expr
    op: CompOp
    right: Expr
    span: SourceSpan


@dataclass
class NotProp:
    prop: Prop
    span: SourceSpan


@dataclass
class AndProp:
    conjuncts: list[Prop]
    span: SourceSpan


@dataclass
class OrProp:
    disjuncts: list[Prop]
    span: SourceSpan


@dataclass
class ImpliesProp:
    ante: Prop
    cons: Prop
    span: SourceSpan


@dataclass
class IffProp:
    left: Prop
    right: Prop
    span: SourceSpan


@dataclass
class ForallProp:
    binders: list[TypedBinder]
    body: Prop
    span: SourceSpan


@dataclass
class ExistsProp:
    binders: list[TypedBinder]
    body: Prop
    span: SourceSpan


@dataclass
class TypedBinder:
    name: str
    type: TypeExpr | None
    span: SourceSpan


@dataclass
class ParenProp:
    inner: Prop
    span: SourceSpan


# A Prop is either a logical connective or an Expr used as a proposition
Prop = Union[
    Comparison,
    NotProp,
    AndProp,
    OrProp,
    ImpliesProp,
    IffProp,
    ForallProp,
    ExistsProp,
    ParenProp,
    Expr,
]


# ── Justification (for have-by and calc lines) ──────────────────


@dataclass
class JustExact:
    term: Expr
    span: SourceSpan


@dataclass
class JustApply:
    term: Expr
    span: SourceSpan


@dataclass
class JustRewrite:
    term: Expr
    span: SourceSpan


@dataclass
class JustMulti:
    steps: list[JustExact | JustApply | JustRewrite | JustExpr | JustTactic]
    span: SourceSpan


@dataclass
class JustExpr:
    term: Expr
    span: SourceSpan


@dataclass
class JustTactic:
    tactic: str  # e.g. "linarith", "norm_num", "ring", "simp"
    span: SourceSpan


Justification = Union[JustExact, JustApply, JustRewrite, JustMulti, JustExpr, JustTactic]


# ── Proof statements ─────────────────────────────────────────────


@dataclass
class AssumeStmt:
    binders: list[AssumeBinder]
    step_id: StepId
    span: SourceSpan


@dataclass
class AssumeBinder:
    name: str
    prop: Prop | None  # None for bare assumes
    span: SourceSpan


@dataclass
class LetStmt:
    name: str
    value: Expr
    step_id: StepId
    span: SourceSpan


@dataclass
class HaveBlockStmt:
    name: str
    prop: Prop
    proof: list[ProofStmt]
    step_id: StepId
    span: SourceSpan


@dataclass
class HaveByStmt:
    name: str
    prop: Prop
    justification: Justification
    step_id: StepId
    span: SourceSpan


@dataclass
class HaveAssignStmt:
    name: str
    value: Expr
    step_id: StepId
    span: SourceSpan


@dataclass
class ShowBlockStmt:
    prop: Prop
    proof: list[ProofStmt]
    step_id: StepId
    span: SourceSpan


@dataclass
class ShowByStmt:
    prop: Prop
    justification: Justification
    step_id: StepId
    span: SourceSpan


@dataclass
class ShowSingleStmt:
    prop: Prop
    step_id: StepId
    span: SourceSpan


@dataclass
class SufficesNamedStmt:
    name: str
    prop: Prop
    proof: list[ProofStmt]
    step_id: StepId
    span: SourceSpan


@dataclass
class SufficesAnonStmt:
    prop: Prop
    proof: list[ProofStmt]
    step_id: StepId
    span: SourceSpan


@dataclass
class ApplyStmt:
    term: Expr
    step_id: StepId
    span: SourceSpan


@dataclass
class ExactStmt:
    term: Expr
    step_id: StepId
    span: SourceSpan


@dataclass
class UseStmt:
    witness: Expr
    step_id: StepId
    span: SourceSpan


@dataclass
class ConstructorStmt:
    step_id: StepId
    span: SourceSpan


@dataclass
class RewriteStmt:
    terms: list[Expr]  # single or list
    target: list[str] | None  # 'at' target(s): ["*"] or ["h1", "h2"] or None
    step_id: StepId
    span: SourceSpan


@dataclass
class CasesDestructStmt:
    scrutinee: Expr
    binders: list[str]
    proof: list[ProofStmt]
    step_id: StepId
    span: SourceSpan


@dataclass
class CaseBranch:
    name: str
    binders: list[str]
    proof: list[ProofStmt]
    span: SourceSpan


@dataclass
class CasesBranchStmt:
    scrutinee: Expr
    branches: list[CaseBranch]
    step_id: StepId
    span: SourceSpan


@dataclass
class ByCasesStmt:
    name: str
    prop: Prop
    then_proof: list[ProofStmt]
    else_proof: list[ProofStmt] | None
    step_id: StepId
    span: SourceSpan


@dataclass
class InductionStmt:
    scrutinee: Expr
    branches: list[CaseBranch]
    step_id: StepId
    span: SourceSpan


@dataclass
class CalcLine:
    op: CompOp
    rhs: Expr
    justification: Justification
    step_id: StepId
    span: SourceSpan


@dataclass
class CalcBlockStmt:
    """calc: with initial expr on next line."""

    initial: Expr
    lines: list[CalcLine]
    step_id: StepId
    span: SourceSpan


@dataclass
class CalcInlineStmt:
    """calc expr with steps below."""

    initial: Expr
    lines: list[CalcLine]
    step_id: StepId
    span: SourceSpan


@dataclass
class HoleStmt:
    name: str | None  # hole name or None for gap
    message: str | None
    step_id: StepId
    span: SourceSpan


@dataclass
class ObtainStmt:
    binders: list[str]  # extracted names, e.g. ["x", "hx"]
    source: Expr  # the hypothesis expression after 'from'
    step_id: StepId
    span: SourceSpan


@dataclass
class TacticStmt:
    tactic: str  # e.g. "linarith", "norm_num", "ring", "simp"
    step_id: StepId
    span: SourceSpan


@dataclass
class LeanEscapeStmt:
    code: str  # raw Lean code (opaque, not parsed)
    step_id: StepId
    span: SourceSpan


ProofStmt = Union[
    AssumeStmt,
    LetStmt,
    HaveBlockStmt,
    HaveByStmt,
    HaveAssignStmt,
    ShowBlockStmt,
    ShowByStmt,
    ShowSingleStmt,
    SufficesNamedStmt,
    SufficesAnonStmt,
    ApplyStmt,
    ExactStmt,
    UseStmt,
    ConstructorStmt,
    RewriteStmt,
    CasesDestructStmt,
    CasesBranchStmt,
    ByCasesStmt,
    InductionStmt,
    CalcBlockStmt,
    CalcInlineStmt,
    ObtainStmt,
    TacticStmt,
    HoleStmt,
    LeanEscapeStmt,
]


# ── File-level declarations ──────────────────────────────────────


@dataclass
class Param:
    name: str
    type: TypeExpr | Prop | None
    span: SourceSpan


@dataclass
class WorldDecl:
    name: list[str]  # dotted name parts
    alias: str | None
    span: SourceSpan


@dataclass
class ModuleDecl:
    name: list[str]  # dotted name parts
    span: SourceSpan


@dataclass
class ImportDecl:
    names: list[str]
    span: SourceSpan


@dataclass
class FromImportDecl:
    module: list[str]  # dotted name parts
    names: list[str]
    span: SourceSpan


@dataclass
class TheoremDecl:
    name: str
    params: list[Param]
    prop: Prop
    proof: list[ProofStmt]
    is_lemma: bool
    span: SourceSpan


@dataclass
class DefDecl:
    name: str
    params: list[Param]
    return_type: TypeExpr | None
    body: list[ProofStmt] | Expr  # proof block or := expr
    span: SourceSpan


@dataclass
class File:
    world: WorldDecl | None
    module: ModuleDecl | None
    imports: list[ImportDecl | FromImportDecl]
    decls: list[TheoremDecl | DefDecl]
    span: SourceSpan
