"""AST builder — transforms Lark CST into typed AST nodes.

Responsibilities:
1. Convert Tree/Token to typed AST nodes
2. Attach source spans from Lark position annotations
3. Assign step IDs (explicit @label or auto-generated)
"""

from __future__ import annotations

from lark import Token, Tree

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
    CompOp,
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
    JustTactic,  # noqa: F811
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
    ShowByStmt,  # noqa: F811
    ShowSingleStmt,
    SourceSpan,
    StepId,
    SufficesAnonStmt,
    SufficesNamedStmt,
    TacticStmt,  # noqa: F811
    TheoremDecl,
    ThisRef,
    TypeAscription,
    TypedBinder,
    TypeExpr,
    TypeName,
    UseStmt,
    WorldDecl,
)

_TRUE_PROP_TYPES = (
    Comparison,
    NotProp,
    AndProp,
    OrProp,
    ImpliesProp,
    IffProp,
    ForallProp,
    ExistsProp,
    ParenProp,
)

_PROP_DATA_NAMES = frozenset(
    {
        "comparison",
        "and_prop",
        "or_prop",
        "implies",
        "iff",
        "not_prop",
        "forall_prop",
        "exists_prop",
        "prop_implies",
        "prop_iff",
        "prop_or",
        "prop_and",
        "prop_not",
    }
)


_RESERVED_KEYWORDS = frozenset(
    {
        "world",
        "module",
        "import",
        "from",
        "theorem",
        "lemma",
        "def",
        "definition",
        "proof",
        "assume",
        "let",
        "have",
        "show",
        "suffices",
        "apply",
        "exact",
        "use",
        "constructor",
        "cases",
        "case",
        "by_cases",
        "else",
        "induction",
        "rewrite",
        "obtain",
        "calc",
        "hole",
        "gap",
        "lean",
        "forall",
        "exists",
        "not",
        "and",
        "or",
        "by",
        "at",
        "as",
        "fun",
        "lambda",
        "this",
        "given",
        "enough",
        "split",
        "implies",
        "iff",
        "either",
    }
)


def _span(tree: Tree | Token) -> SourceSpan:
    """Extract SourceSpan from a Lark Tree or Token."""
    meta = getattr(tree, "meta", None)
    if meta and hasattr(meta, "line") and meta.line is not None:
        return SourceSpan(
            start_line=meta.line,
            start_col=meta.column - 1,  # Lark is 1-indexed
            end_line=meta.end_line or meta.line,
            end_col=(meta.end_column or meta.column) - 1,
        )
    if isinstance(tree, Token) and tree.line is not None and tree.column is not None:
        end_col = tree.end_column if tree.end_column is not None else tree.column
        return SourceSpan(
            start_line=tree.line,
            start_col=tree.column - 1,
            end_line=tree.end_line or tree.line,
            end_col=end_col - 1,
        )
    return SourceSpan.unknown()


def _token_str(t: Token) -> str:
    return str(t)


def _find_child(tree: Tree, name: str) -> Tree | None:
    for c in tree.children:
        if isinstance(c, Tree) and c.data == name:
            return c
    return None


def _find_token(tree: Tree, typ: str) -> Token | None:
    for c in tree.children:
        if isinstance(c, Token) and c.type == typ:
            return c
    return None


def _find_all_tokens(tree: Tree, typ: str) -> list[Token]:
    return [c for c in tree.children if isinstance(c, Token) and c.type == typ]


def _find_all_children(tree: Tree, name: str) -> list[Tree]:
    return [c for c in tree.children if isinstance(c, Tree) and c.data == name]


# ── Step ID assignment ───────────────────────────────────────────


class _StepCounter:
    """Tracks auto-assigned step indices within a theorem.

    Generates hierarchical step IDs reflecting proof nesting:
    ``T7.1`` (top level), ``T7.2.have.1`` (inside have at step 2),
    ``T7.3.pos.1`` (inside 'pos' case branch at step 3).

    Use ``push(kind)`` / ``pop()`` around nested proof blocks.
    """

    def __init__(self, theorem_name: str) -> None:
        self.theorem_name = theorem_name
        self._prefix: tuple[str, ...] = (theorem_name,)
        self._local_index = 0
        self._seen_labels: set[str] = set()
        self._stack: list[tuple[tuple[str, ...], int]] = []

    def next(self, explicit_label: StepId | None) -> StepId:
        self._local_index += 1
        if explicit_label is not None:
            label_str = str(explicit_label)
            if label_str in self._seen_labels:
                raise ValueError(
                    f"Duplicate step label @{label_str} in theorem '{self.theorem_name}'"
                )
            self._seen_labels.add(label_str)
            return explicit_label
        parts = self._prefix + (str(self._local_index),)
        auto = StepId(parts, is_auto=True)
        auto_str = str(auto)
        if auto_str in self._seen_labels:
            raise ValueError(
                f"Auto-generated step ID {auto_str} collides with explicit "
                f"label in theorem '{self.theorem_name}'"
            )
        self._seen_labels.add(auto_str)
        return auto

    def push(self, kind: str) -> None:
        """Enter a nested proof block. Children get IDs like parent.kind.N."""
        self._stack.append((self._prefix, self._local_index))
        self._prefix = self._prefix + (str(self._local_index), kind)
        self._local_index = 0

    def pop(self) -> None:
        """Exit a nested proof block, restoring the parent counter."""
        self._prefix, self._local_index = self._stack.pop()


def _extract_step_label(tree: Tree) -> StepId | None:
    """Extract explicit @step_label from a proof statement tree."""
    label_tree = _find_child(tree, "step_label")
    if label_tree is None:
        return None
    step_id_tree = _find_child(label_tree, "step_id")
    if step_id_tree is None:
        return None
    parts = [_token_str(t) for t in step_id_tree.children if isinstance(t, Token)]
    return StepId(tuple(parts))


# ── Expression builders ─────────────────────────────────────────


def _build_expr(tree: Tree | Token) -> Expr:
    """Build an Expr from a CST node."""
    if isinstance(tree, Token):
        if tree.type == "NAME":
            return NameRef(name=str(tree), span=_span(tree))
        if tree.type == "NUMBER":
            return NumberLit(value=str(tree), span=_span(tree))
        raise ValueError(f"Unexpected token in expr: {tree.type}")

    data = tree.data
    sp = _span(tree)

    if data == "name_ref":
        tok = tree.children[0]
        return NameRef(name=str(tok), span=sp)

    if data == "number_lit":
        tok = tree.children[0]
        return NumberLit(value=str(tok), span=sp)

    if data == "this_ref":
        return ThisRef(span=sp)

    if data in ("add", "sub", "mul", "div"):
        op_map = {"add": BinOp.ADD, "sub": BinOp.SUB, "mul": BinOp.MUL, "div": BinOp.DIV}
        left = _build_expr(tree.children[0])
        right = _build_expr(tree.children[1])
        return BinOpExpr(left=left, op=op_map[data], right=right, span=sp)

    if data == "neg":
        return NegExpr(expr=_build_expr(tree.children[0]), span=sp)

    if data == "call":
        fn = _build_expr(tree.children[0])
        args: list[Expr] = []
        for child in tree.children[1:]:
            if isinstance(child, Tree) and child.data == "args":
                args = [_build_expr(c) for c in child.children if _is_expr_node(c)]
                break
        return CallExpr(fn=fn, args=args, span=sp)

    if data == "field_access":
        obj = _build_expr(tree.children[0])
        field_tok = tree.children[1]
        return FieldAccessExpr(obj=obj, field=str(field_tok), span=sp)

    if data == "fun_expr":
        params_tree = _find_child(tree, "fun_params")
        params = _build_fun_params(params_tree) if params_tree else []
        body = _build_expr(tree.children[-1])
        return FunExpr(params=params, body=body, span=sp)

    if data == "lambda_expr":
        tok = _find_token(tree, "NAME")
        body = _build_expr(tree.children[-1])
        return LambdaExpr(param=str(tok), body=body, span=sp)

    if data == "type_ascription":
        subtrees = [c for c in tree.children if isinstance(c, Tree)]
        e = _build_expr(subtrees[0])
        t = _build_type(subtrees[1])
        return TypeAscription(expr=e, type=t, span=sp)

    # Dotted name used as expression: type_name from type_expr grammar
    if data == "type_name":
        return _build_dotted_as_expr(tree)

    # Parenthesized expression: paren_expr: LPAR prop RPAR
    # Grammar routes all paren content through the prop chain, even pure expressions.
    # Build via _build_prop; only wrap in ParenProp if result is a true proposition.
    if data == "paren_expr":
        inner = [c for c in tree.children if isinstance(c, Tree)]
        if inner:
            child = inner[0]
            if isinstance(child, Tree) and child.data in _PROP_DATA_NAMES:
                result = _build_prop(child)
                if isinstance(result, _TRUE_PROP_TYPES):
                    return ParenProp(inner=result, span=sp)  # type: ignore[return-value]
                return result  # type: ignore[return-value]
            return _build_expr(child)

    # Legacy: anonymous (expr) in primary_expr
    if data == "primary_expr":
        inner = [c for c in tree.children if isinstance(c, Tree)]
        if inner:
            return _build_expr(inner[0])

    # Fallback: if it has a single child, delegate
    if len(tree.children) == 1:
        child = tree.children[0]
        if isinstance(child, Tree) and child.data in _PROP_DATA_NAMES:
            return _build_prop(child)  # type: ignore[return-value]  # Prop in expr position
        return _build_expr(child)

    raise ValueError(f"Cannot build expr from: {data}")


def _is_expr_node(node: Tree | Token) -> bool:
    """Check if a CST node represents an expression (not a punctuation token)."""
    if isinstance(node, Token):
        return node.type in ("NAME", "NUMBER")
    return True


def _build_fun_params(tree: Tree) -> list[FunParam]:
    params = []
    for child in tree.children:
        if isinstance(child, Tree) and child.data == "fun_param":
            tok = _find_token(child, "NAME")
            # Typed: (name : type)
            type_tree = None
            for c in child.children:
                if isinstance(c, Tree):
                    type_tree = c
                    break
            params.append(
                FunParam(
                    name=str(tok),
                    type=_build_type(type_tree) if type_tree else None,
                    span=_span(child),
                )
            )
        elif isinstance(child, Token) and child.type == "NAME":
            params.append(FunParam(name=str(child), type=None, span=_span(child)))
    return params


def _build_dotted_as_expr(tree: Tree) -> Expr:
    """Build a dotted name (from type_name rule) as an expression."""
    dotted = _find_child(tree, "dotted_name")
    if dotted is None:
        # Single name
        tok = tree.children[0]
        return NameRef(name=str(tok), span=_span(tree))
    parts = [str(t) for t in dotted.children if isinstance(t, Token)]
    if len(parts) == 1:
        return NameRef(name=parts[0], span=_span(tree))
    return DottedNameRef(parts=parts, span=_span(tree))


# ── Type builders ────────────────────────────────────────────────


def _build_type(tree: Tree | Token) -> TypeExpr:
    if isinstance(tree, Token):
        return TypeName(parts=[str(tree)], span=_span(tree))

    data = tree.data
    sp = _span(tree)

    if data == "type_name":
        dotted = _find_child(tree, "dotted_name")
        if dotted:
            parts = [str(t) for t in dotted.children if isinstance(t, Token)]
        else:
            parts = [str(tree.children[0])]
        return TypeName(parts=parts, span=sp)

    if data == "type_atom":
        # Parenthesized type: (type_expr) — skip LPAR/RPAR tokens
        type_children = [c for c in tree.children if isinstance(c, Tree)]
        if type_children:
            return _build_type(type_children[0])

    if data == "arrow_type":
        lhs = _build_type(tree.children[0])
        rhs = _build_type(tree.children[1])
        return ArrowType(lhs=lhs, rhs=rhs, span=sp)

    if data == "set_type":
        type_children = [c for c in tree.children if isinstance(c, Tree)]
        elem = _build_type(type_children[0])
        return SetType(elem=elem, span=sp)

    if data == "prod_type":
        type_children = [c for c in tree.children if isinstance(c, Tree)]
        left = _build_type(type_children[0])
        right = _build_type(type_children[1])
        return ProdType(left=left, right=right, span=sp)

    if data == "type_arrow":
        if len(tree.children) == 1:
            return _build_type(tree.children[0])
        lhs = _build_type(tree.children[0])
        rhs = _build_type(tree.children[1])
        return ArrowType(lhs=lhs, rhs=rhs, span=sp)

    raise ValueError(f"Cannot build type from: {data}")


# ── Proposition builders ─────────────────────────────────────────


def _build_prop(tree: Tree | Token) -> Prop:
    if isinstance(tree, Token):
        return _build_expr(tree)

    data = tree.data
    sp = _span(tree)

    if data == "comparison":
        left = _build_expr(tree.children[0])
        op_tree = tree.children[1]
        right = _build_expr(tree.children[2])
        op = _build_comp_op(op_tree)
        return Comparison(left=left, op=op, right=right, span=sp)

    if data == "and_prop":
        conjuncts = [_build_prop(c) for c in tree.children if isinstance(c, Tree)]
        return AndProp(conjuncts=conjuncts, span=sp)

    if data == "or_prop":
        disjuncts = [_build_prop(c) for c in tree.children if isinstance(c, Tree)]
        return OrProp(disjuncts=disjuncts, span=sp)

    if data == "implies":
        ante = _build_prop(tree.children[0])
        cons = _build_prop(tree.children[1])
        return ImpliesProp(ante=ante, cons=cons, span=sp)

    if data == "iff":
        iff_left = _build_prop(tree.children[0])
        iff_right = _build_prop(tree.children[1])
        return IffProp(left=iff_left, right=iff_right, span=sp)

    if data == "not_prop":
        inner = _build_prop(tree.children[0])
        return NotProp(prop=inner, span=sp)

    if data == "forall_prop":
        binder_tree = _find_child(tree, "typed_binder") or _find_child(tree, "untyped_binder")
        assert binder_tree is not None, "forall_prop must have a binder"
        binders = _build_single_binder(binder_tree)
        body = _build_prop(tree.children[-1])
        return ForallProp(binders=binders, body=body, span=sp)

    if data == "exists_prop":
        binder_tree = _find_child(tree, "typed_binder") or _find_child(tree, "untyped_binder")
        assert binder_tree is not None, "exists_prop must have a binder"
        binders = _build_single_binder(binder_tree)
        body = _build_prop(tree.children[-1])
        return ExistsProp(binders=binders, body=body, span=sp)

    if data == "paren_expr":
        inner_trees = [c for c in tree.children if isinstance(c, Tree)]
        inner = _build_prop(inner_trees[0])
        return ParenProp(inner=inner, span=sp)

    if data == "prop_block":
        return _build_prop(tree.children[0])

    # For prop_and, prop_or etc. with single child (no connective)
    single_child_props = ("prop_and", "prop_not", "prop_or", "prop_iff", "prop_implies")
    if data in single_child_props and len(tree.children) == 1:
        return _build_prop(tree.children[0])

    # Fall through to expression
    return _build_expr(tree)


def _build_comp_op(tree: Tree) -> CompOp:
    op_map = {"eq": CompOp.EQ, "lt": CompOp.LT, "le": CompOp.LE, "gt": CompOp.GT, "ge": CompOp.GE}
    return op_map[tree.data]


def _build_single_binder(tree: Tree) -> list[TypedBinder]:
    """Build binders from a forall_binder (typed_binder or untyped_binder).

    Returns a list — typed_binder may contain multiple names (forall n m: T,).
    """
    sp = _span(tree)
    if tree.data == "typed_binder":
        names = [str(t) for t in tree.children if isinstance(t, Token) and t.type == "NAME"]
        type_child = [c for c in tree.children if isinstance(c, Tree)]
        type_expr = _build_type(type_child[0]) if type_child else None
        return [TypedBinder(name=n, type=type_expr, span=sp) for n in names]
    if tree.data == "untyped_binder":
        name = str(_find_token(tree, "NAME"))
        return [TypedBinder(name=name, type=None, span=sp)]
    raise ValueError(f"Unexpected binder tree: {tree.data}")


# ── Justification builders ───────────────────────────────────────

_JUST_NAMES = {
    "just_exact",
    "just_apply",
    "just_rewrite",
    "just_tactic",
    "just_multi",
    "just_expr",
    "justification",
}
_COMP_OP_NAMES = {"eq", "lt", "le", "gt", "ge", "comp_op"}


def _find_comp_op_child(tree: Tree) -> Tree | None:
    """Find a comp_op subtree (may be aliased as eq, lt, le, gt, ge)."""
    for c in tree.children:
        if isinstance(c, Tree) and c.data in _COMP_OP_NAMES:
            return c
    return None


def _find_justification_child(tree: Tree) -> Tree:
    """Find the justification subtree in a CST node.

    With LALR grammar, justification appears as a 'justification' wrapper
    containing inline_step children (just_exact, just_apply, etc.).
    """
    for c in tree.children:
        if isinstance(c, Tree) and c.data in _JUST_NAMES:
            return c
    raise ValueError(f"No justification child found in {tree.data}")


def _build_justification(tree: Tree) -> Justification:
    data = tree.data
    sp = _span(tree)

    if data == "just_exact":
        return JustExact(term=_build_expr(tree.children[0]), span=sp)
    if data == "just_apply":
        return JustApply(term=_build_expr(tree.children[0]), span=sp)
    if data == "just_rewrite":
        return JustRewrite(term=_build_expr(tree.children[0]), span=sp)
    if data == "just_tactic":
        tactic_tok = _find_token(tree, "TACTIC_KW")
        return JustTactic(tactic=str(tactic_tok), span=sp)
    if data == "just_expr":
        return JustExpr(term=_build_expr(tree.children[0]), span=sp)
    if data == "justification":
        # justification: inline_step (";" inline_step)*
        # Single step → unwrap. Multiple → JustMulti.
        step_trees = [c for c in tree.children if isinstance(c, Tree)]
        if len(step_trees) == 1:
            return _build_justification(step_trees[0])
        steps: list[JustExact | JustApply | JustRewrite | JustExpr | JustTactic] = []
        for child in step_trees:
            step = _build_justification(child)
            assert not isinstance(step, JustMulti), "nested JustMulti not allowed"
            steps.append(step)
        return JustMulti(steps=steps, span=sp)
    if data == "just_multi":
        # Legacy: inline_steps wrapper (should not appear with new grammar)
        steps_tree = tree.children[0]
        steps2: list[JustExact | JustApply | JustRewrite | JustExpr | JustTactic] = []
        for child in steps_tree.children:
            if isinstance(child, Tree):
                step = _build_justification(child)
                assert not isinstance(step, JustMulti), "nested JustMulti not allowed"
                steps2.append(step)
        return JustMulti(steps=steps2, span=sp)

    raise ValueError(f"Cannot build justification from: {data}")


# ── Proof statement builders ─────────────────────────────────────


def _build_proof_block(tree: Tree, counter: _StepCounter) -> list[ProofStmt]:
    """Build a list of proof statements from a proof_block tree."""
    stmts: list[ProofStmt] = []
    for item in tree.children:
        if not isinstance(item, Tree):
            continue
        if item.data == "proof_item":
            # proof_item has one child: the actual statement
            for child in item.children:
                if isinstance(child, Tree):
                    stmts.append(_build_proof_stmt(child, counter))
                    break
        else:
            # Direct statement (shouldn't happen with current grammar, but be safe)
            stmts.append(_build_proof_stmt(item, counter))
    return stmts


def _build_proof_stmt(tree: Tree, counter: _StepCounter) -> ProofStmt:
    """Build a single proof statement from its CST node."""
    data = tree.data
    sp = _span(tree)
    label = _extract_step_label(tree)

    if data == "assume_stmt":
        binders_tree = _find_child(tree, "assume_binders")
        assert binders_tree is not None, "assume_stmt must have assume_binders"
        binders = _build_assume_binders(binders_tree)
        return AssumeStmt(binders=binders, step_id=counter.next(label), span=sp)

    if data == "let_stmt":
        name = str(_find_token(tree, "NAME"))
        value = _build_expr(_find_expr_child(tree))
        return LetStmt(name=name, value=value, step_id=counter.next(label), span=sp)

    if data == "have_block":
        name = str(_find_token(tree, "NAME"))
        prop = _build_prop(_find_prop_child(tree))
        block = _find_child(tree, "proof_block")
        assert block is not None, "have_block must have proof_block"
        step_id = counter.next(label)
        counter.push("have")
        proof = _build_proof_block(block, counter)
        counter.pop()
        return HaveBlockStmt(name=name, prop=prop, proof=proof, step_id=step_id, span=sp)

    if data == "have_by":
        name = str(_find_token(tree, "NAME"))
        prop = _build_prop(_find_prop_child(tree))
        just = _build_justification(_find_justification_child(tree))
        return HaveByStmt(
            name=name,
            prop=prop,
            justification=just,
            step_id=counter.next(label),
            span=sp,
        )

    if data == "have_assign":
        name = str(_find_token(tree, "NAME"))
        value = _build_expr(_find_expr_child(tree))
        return HaveAssignStmt(name=name, value=value, step_id=counter.next(label), span=sp)

    if data == "show_block":
        prop = _build_prop(_find_prop_child(tree))
        block = _find_child(tree, "proof_block")
        assert block is not None, "show_block must have proof_block"
        step_id = counter.next(label)
        counter.push("show")
        proof = _build_proof_block(block, counter)
        counter.pop()
        return ShowBlockStmt(prop=prop, proof=proof, step_id=step_id, span=sp)

    if data == "show_by":
        prop = _build_prop(_find_prop_child(tree))
        just = _build_justification(_find_justification_child(tree))
        return ShowByStmt(prop=prop, justification=just, step_id=counter.next(label), span=sp)

    if data == "show_single":
        prop = _build_prop(_find_prop_child(tree))
        return ShowSingleStmt(prop=prop, step_id=counter.next(label), span=sp)

    if data == "suffices_named":
        name = str(_find_token(tree, "NAME"))
        prop = _build_prop(_find_prop_child(tree))
        block = _find_child(tree, "proof_block")
        assert block is not None, "suffices_named must have proof_block"
        step_id = counter.next(label)
        counter.push("suffices")
        proof = _build_proof_block(block, counter)
        counter.pop()
        return SufficesNamedStmt(name=name, prop=prop, proof=proof, step_id=step_id, span=sp)

    if data == "suffices_anon":
        prop = _build_prop(_find_prop_child(tree))
        block = _find_child(tree, "proof_block")
        assert block is not None, "suffices_anon must have proof_block"
        step_id = counter.next(label)
        counter.push("suffices")
        proof = _build_proof_block(block, counter)
        counter.pop()
        return SufficesAnonStmt(prop=prop, proof=proof, step_id=step_id, span=sp)

    if data == "suffices_anon_bare":
        # LALR bare-NAME form: "suffices NAME :" — NAME is the prop
        name_tok = _find_token(tree, "NAME")
        assert name_tok is not None, "suffices_anon_bare must have NAME"
        prop = NameRef(name=str(name_tok), span=_span(name_tok))
        block = _find_child(tree, "proof_block")
        assert block is not None, "suffices_anon_bare must have proof_block"
        step_id = counter.next(label)
        counter.push("suffices")
        proof = _build_proof_block(block, counter)
        counter.pop()
        return SufficesAnonStmt(prop=prop, proof=proof, step_id=step_id, span=sp)

    if data == "apply_stmt":
        term = _build_expr(_find_expr_child(tree))
        return ApplyStmt(term=term, step_id=counter.next(label), span=sp)

    if data == "exact_stmt":
        term = _build_expr(_find_expr_child(tree))
        return ExactStmt(term=term, step_id=counter.next(label), span=sp)

    if data == "use_stmt":
        witness = _build_expr(_find_expr_child(tree))
        return UseStmt(witness=witness, step_id=counter.next(label), span=sp)

    if data == "constructor_stmt":
        return ConstructorStmt(step_id=counter.next(label), span=sp)

    if data == "rewrite_stmt":
        terms = []
        rw_list = _find_child(tree, "rewrite_list")
        if rw_list:
            terms = [_build_expr(c) for c in rw_list.children if _is_expr_node(c)]
        else:
            expr_child = _find_expr_child(tree)
            if expr_child:
                terms = [_build_expr(expr_child)]
        # Parse rewrite target: at *, at h1, h2, or None
        target = None
        at_star = _find_child(tree, "rewrite_at_star")
        at_names = _find_child(tree, "rewrite_at_names")
        if at_star is not None:
            target = ["*"]
        elif at_names is not None:
            target = [
                str(t) for t in at_names.children if isinstance(t, Token) and t.type == "NAME"
            ]
        return RewriteStmt(terms=terms, target=target, step_id=counter.next(label), span=sp)

    if data == "cases_destruct":
        scrutinee = _build_expr(_find_expr_child(tree))
        name_list = _find_child(tree, "name_list")
        binder_names = (
            [str(t) for t in name_list.children if isinstance(t, Token)] if name_list else []
        )
        block = _find_child(tree, "proof_block")
        assert block is not None, "cases_destruct must have proof_block"
        step_id = counter.next(label)
        counter.push("rcases")
        proof = _build_proof_block(block, counter)
        counter.pop()
        return CasesDestructStmt(
            scrutinee=scrutinee,
            binders=binder_names,
            proof=proof,
            step_id=step_id,
            span=sp,
        )

    if data == "cases_branch":
        scrutinee = _build_expr(_find_expr_child(tree))
        branches = [_build_case_branch(b, counter) for b in _find_all_children(tree, "case_branch")]
        return CasesBranchStmt(
            scrutinee=scrutinee,
            branches=branches,
            step_id=counter.next(label),
            span=sp,
        )

    if data in ("by_cases_else", "by_cases_only"):
        name = str(_find_token(tree, "NAME"))
        prop = _build_prop(_find_prop_child(tree))
        blocks = _find_all_children(tree, "proof_block")
        step_id = counter.next(label)
        counter.push("then")
        then_proof = _build_proof_block(blocks[0], counter)
        counter.pop()
        else_proof = None
        if len(blocks) > 1:
            counter.push("else")
            else_proof = _build_proof_block(blocks[1], counter)
            counter.pop()
        return ByCasesStmt(
            name=name,
            prop=prop,
            then_proof=then_proof,
            else_proof=else_proof,
            step_id=step_id,
            span=sp,
        )

    if data == "induction_stmt":
        scrutinee = _build_expr(_find_expr_child(tree))
        branches = [_build_case_branch(b, counter) for b in _find_all_children(tree, "case_branch")]
        return InductionStmt(
            scrutinee=scrutinee,
            branches=branches,
            step_id=counter.next(label),
            span=sp,
        )

    if data == "calc_block":
        initial_tree = _find_child(tree, "calc_initial_line")
        assert initial_tree is not None, "calc_block must have calc_initial_line"
        initial = _build_expr(initial_tree.children[0])
        lines = [_build_calc_line(c, counter) for c in _find_all_children(tree, "calc_step_line")]
        return CalcBlockStmt(initial=initial, lines=lines, step_id=counter.next(label), span=sp)

    if data == "calc_inline":
        initial = _build_expr(_find_expr_child(tree))
        lines = [_build_calc_line(c, counter) for c in _find_all_children(tree, "calc_step_line")]
        return CalcInlineStmt(initial=initial, lines=lines, step_id=counter.next(label), span=sp)

    if data == "hole_stmt":
        name_tok = _find_token(tree, "NAME")
        str_tok = _find_token(tree, "STRING")
        hole_name: str | None = str(name_tok) if name_tok else None
        message = str(str_tok).strip('"') if str_tok else None
        return HoleStmt(name=hole_name, message=message, step_id=counter.next(label), span=sp)

    if data == "obtain_stmt":
        binders_tree = _find_child(tree, "obtain_binders")
        assert binders_tree is not None, "obtain_stmt must have obtain_binders"
        binder_names = [str(t) for t in binders_tree.children if isinstance(t, Token)]
        source = _build_expr(_find_expr_child(tree))
        return ObtainStmt(binders=binder_names, source=source, step_id=counter.next(label), span=sp)

    if data == "tactic_stmt":
        tactic_tok = _find_token(tree, "TACTIC_KW")
        return TacticStmt(tactic=str(tactic_tok), step_id=counter.next(label), span=sp)

    if data == "lean_brace_stmt":
        block_tok = _find_token(tree, "LEAN_BRACE_BLOCK")
        raw = str(block_tok) if block_tok else "{}"
        code = raw[1:-1].strip()  # strip outer { } and whitespace
        if not code:
            raise ValueError(
                f"Empty lean block at line {sp.start_line}. Write lean code between the braces."
            )
        return LeanEscapeStmt(code=code, step_id=counter.next(label), span=sp)

    raise ValueError(f"Unknown proof statement: {data}")


def _build_assume_binders(tree: Tree) -> list[AssumeBinder]:
    binders = []
    for child in tree.children:
        if not isinstance(child, Tree):
            continue
        sp = _span(child)
        if child.data == "typed_assume":
            name = str(_find_token(child, "NAME"))
            prop = _build_prop(_find_prop_child(child))
            binders.append(AssumeBinder(name=name, prop=prop, span=sp))
        elif child.data == "bare_assume":
            name = str(_find_token(child, "NAME"))
            binders.append(AssumeBinder(name=name, prop=None, span=sp))
    return binders


def _build_case_branch(tree: Tree, counter: _StepCounter) -> CaseBranch:
    names = _find_all_tokens(tree, "NAME")
    name = str(names[0]) if names else ""
    name_list = _find_child(tree, "name_list")
    binders = [str(t) for t in name_list.children if isinstance(t, Token)] if name_list else []
    block = _find_child(tree, "proof_block")
    assert block is not None, "case_branch must have proof_block"
    counter.push(name or "case")
    proof = _build_proof_block(block, counter)
    counter.pop()
    return CaseBranch(name=name, binders=binders, proof=proof, span=_span(tree))


def _build_calc_line(tree: Tree, counter: _StepCounter) -> CalcLine:
    sp = _span(tree)
    label = _extract_step_label(tree)
    op_tree = _find_comp_op_child(tree)
    op = _build_comp_op(op_tree) if op_tree else CompOp.EQ
    # Find the expression (rhs of the relation)
    skip = _COMP_OP_NAMES | {"step_label"} | _JUST_NAMES
    expr_children = [c for c in tree.children if isinstance(c, Tree) and c.data not in skip]
    rhs = _build_expr(expr_children[0]) if expr_children else _build_expr(tree.children[0])
    try:
        just = _build_justification(_find_justification_child(tree))
    except ValueError:
        just = JustExpr(term=NameRef("sorry", SourceSpan.unknown()), span=sp)
    return CalcLine(op=op, rhs=rhs, justification=just, step_id=counter.next(label), span=sp)


def _find_expr_child(tree: Tree) -> Tree | Token:
    """Find the first expression-like child in a tree.

    Skips known non-expression subtrees (step_label, justification, etc).
    """
    skip = {
        "step_label",
        "proof_block",
        "name_list",
        "rewrite_list",
        "case_branch",
        "assume_binders",
        "obtain_binders",
        "comp_op",
        "forall_binder",
        "calc_initial_line",
        "calc_step_line",
        "params",
    } | _JUST_NAMES
    # Also skip prop-like trees — they'll be found by _find_prop_child
    prop_names = _PROP_DATA_NAMES | {"paren_expr"}
    for c in tree.children:
        if isinstance(c, Token):
            if c.type in ("NAME", "NUMBER"):
                # Be careful: NAME might be a keyword or the statement's own name
                continue
            continue
        if isinstance(c, Tree):
            if c.data in skip or c.data in prop_names:
                continue
            return c
    # Fallback: return last non-Token child
    for c in reversed(tree.children):
        if isinstance(c, Tree) and c.data not in skip:
            return c
    # Last resort: first NAME token
    for c in tree.children:
        if isinstance(c, Token) and c.type == "NAME":
            return c
    raise ValueError(f"No expr child found in {tree.data}")


def _find_prop_child(tree: Tree) -> Tree | Token:
    """Find the first proposition-like child."""
    prop_names = _PROP_DATA_NAMES | {"paren_expr"}
    skip = {
        "step_label",
        "justification",
        "proof_block",
        "name_list",
        "assume_binders",
        "case_branch",
        "params",
        "prop_block",
    }
    # First pass: find an explicit prop node
    for c in tree.children:
        if isinstance(c, Tree) and c.data in prop_names:
            return c
    # Second pass: find a prop_block
    for c in tree.children:
        if isinstance(c, Tree) and c.data == "prop_block":
            return c
    # Third pass: any non-skipped tree (expression used as prop)
    for c in tree.children:
        if isinstance(c, Tree) and c.data not in skip:
            return c
    raise ValueError(f"No prop child found in {tree.data}")


def _looks_like_prop(tree: Tree) -> bool:
    """Heuristic: does this tree look like a proposition?"""
    prop_data = _PROP_DATA_NAMES | {"paren_expr"}
    if tree.data in prop_data:
        return True
    # Any expression can serve as a prop
    return True


# ── Declaration builders ─────────────────────────────────────────


def _build_param_type(tree: Tree) -> TypeExpr | Prop:
    """Build a type or prop from a param_type subtree.

    param_type can produce param_arrow, param_set_type, param_prod_type,
    param_paren, or fall through to prop (via ?param_type_atom inlining).
    """
    data = tree.data
    sp = _span(tree)

    if data == "param_arrow":
        children = [c for c in tree.children if isinstance(c, Tree)]
        lhs = _build_param_type(children[0])
        rhs = _build_param_type(children[1])
        return ArrowType(
            lhs=_coerce_to_type(lhs),
            rhs=_coerce_to_type(rhs),
            span=sp,
        )
    if data == "param_set_type":
        children = [c for c in tree.children if isinstance(c, Tree)]
        elem = _build_param_type(children[0])
        return SetType(elem=_coerce_to_type(elem), span=sp)
    if data == "param_prod_type":
        children = [c for c in tree.children if isinstance(c, Tree)]
        left = _build_param_type(children[0])
        right = _build_param_type(children[1])
        return ProdType(
            left=_coerce_to_type(left),
            right=_coerce_to_type(right),
            span=sp,
        )
    if data == "param_paren":
        children = [c for c in tree.children if isinstance(c, Tree)]
        return _build_param_type(children[0])

    # Prop fallthrough (inlined by ?param_type_atom)
    return _build_prop(tree)


def _coerce_to_type(node: TypeExpr | Prop) -> TypeExpr:
    """Coerce a prop/expr node to TypeExpr if it's a simple name.

    NameRef("Nat") → TypeName(["Nat"]).  Already a TypeExpr → return as-is.
    """
    if isinstance(node, (TypeName, ArrowType, SetType, ProdType)):
        return node
    if isinstance(node, NameRef):
        return TypeName(parts=[node.name], span=node.span)
    # Complex prop used as type — wrap in TypeName if possible
    raise ValueError(f"Cannot coerce {type(node).__name__} to TypeExpr")


def _build_params(tree: Tree) -> list[Param]:
    params = []
    for child in tree.children:
        if not isinstance(child, Tree) or child.data != "param":
            continue
        sp = _span(child)
        name_tok = _find_token(child, "NAME")
        name = str(name_tok) if name_tok else ""
        # Check for type/prop annotation via param_type
        type_or_prop: TypeExpr | Prop | None = None
        for c in child.children:
            if isinstance(c, Tree):
                type_or_prop = _build_param_type(c)
                break
        params.append(Param(name=name, type=type_or_prop, span=sp))
    return params


def _build_dotted_name_parts(tree: Tree) -> list[str]:
    """Extract name parts from a dotted_name tree."""
    return [str(t) for t in tree.children if isinstance(t, Token)]


def _build_theorem(tree: Tree) -> TheoremDecl:
    sp = _span(tree)
    # Determine if lemma — check for kw_lemma tree in children
    is_lemma = any(isinstance(c, Tree) and c.data == "kw_lemma" for c in tree.children)

    name_tok = _find_token(tree, "NAME")
    name = str(name_tok) if name_tok else ""

    # Find params
    params_tree = _find_child(tree, "params")
    params = _build_params(params_tree) if params_tree else []

    # Find proposition — either after -> or in prop_block
    prop_block = _find_child(tree, "prop_block")
    prop = _build_prop(prop_block) if prop_block else _build_prop(_find_prop_child(tree))

    # Build proof block
    proof_block = _find_child(tree, "proof_block")
    counter = _StepCounter(name)
    proof = _build_proof_block(proof_block, counter) if proof_block else []

    return TheoremDecl(name=name, params=params, prop=prop, proof=proof, is_lemma=is_lemma, span=sp)


def _build_def(tree: Tree) -> DefDecl:
    sp = _span(tree)
    name_tok = _find_token(tree, "NAME")
    name = str(name_tok) if name_tok else ""

    params_tree = _find_child(tree, "params")
    params = _build_params(params_tree) if params_tree else []

    # Return type
    return_type = None
    for c in tree.children:
        type_data = ("type_name", "arrow_type", "type_arrow", "set_type", "prod_type")
        if isinstance(c, Tree) and c.data in type_data:
            return_type = _build_type(c)
            break

    # Body: proof_block or expr
    body: list[ProofStmt] | Expr
    proof_block = _find_child(tree, "proof_block")
    if proof_block:
        counter = _StepCounter(name)
        body = _build_proof_block(proof_block, counter)
    else:
        # For definition := form, body is the last Tree child (after type)
        type_names = {"type_name", "arrow_type", "type_arrow", "set_type", "prod_type", "params"}
        body_tree = None
        for c in reversed(tree.children):
            if isinstance(c, Tree) and c.data not in type_names:
                body_tree = c
                break
        body = _build_expr(body_tree) if body_tree else _build_expr(_find_expr_child(tree))

    return DefDecl(name=name, params=params, return_type=return_type, body=body, span=sp)


# ── Keyword validation ───────────────────────────────────────────

# Tree data names where a NAME child is a user-defined binding (not a reference).
_BINDING_CONTEXTS = frozenset(
    {
        "param",
        "theorem_decl",
        "def_decl",
        "assume_binder",
        "typed_assume",
        "bare_assume",
        "have_block",
        "have_by",
        "have_assign",
        "let_stmt",
        "suffices_named",
        "by_cases_else",
        "by_cases_only",
        "obtain_binders",
        "typed_binder",
        "untyped_binder",
        "fun_param",
    }
)


def _validate_no_keyword_names(tree: Tree) -> None:
    """Raise ValueError if any NAME token in a binding position is a keyword."""
    stack = [tree]
    while stack:
        node = stack.pop()
        if not isinstance(node, Tree):
            continue
        if node.data in _BINDING_CONTEXTS:
            for c in node.children:
                if isinstance(c, Token) and c.type == "NAME" and str(c) in _RESERVED_KEYWORDS:
                    line = c.line if c.line else "?"
                    raise ValueError(f"Reserved keyword '{c}' used as identifier at line {line}")
        stack.extend(node.children)


# ── Top-level builder ────────────────────────────────────────────


def build_ast(tree: Tree) -> File:
    """Build a typed AST from a Lark parse tree.

    Args:
        tree: Lark Tree from parse().

    Returns:
        File node with all declarations.
    """
    # LALR contextual lexer allows keywords as NAME in some positions.
    # Validate that no NAME token in a binding position is a keyword.
    _validate_no_keyword_names(tree)

    world = None
    module = None
    imports: list[ImportDecl | FromImportDecl] = []
    decls: list[TheoremDecl | DefDecl] = []
    seen_decl_names: dict[str, int] = {}  # name → first line

    for item in tree.children:
        if not isinstance(item, Tree):
            continue
        data = item.data
        sp = _span(item)

        if data == "world_decl":
            if world is not None:
                raise ValueError(
                    f"Duplicate world declaration at line {sp.start_line}. "
                    f"Previous: '{'.'.join(world.name)}'"
                )
            dotted = _find_child(item, "dotted_name")
            parts = _build_dotted_name_parts(dotted) if dotted else []
            # Alias is a standalone NAME token (not inside dotted_name).
            # Lark discards the "as" literal, so any NAME directly in
            # world_decl's children (not inside a subtree) is the alias.
            alias = None
            for c in item.children:
                if isinstance(c, Token) and c.type == "NAME":
                    alias = str(c)
            world = WorldDecl(name=parts, alias=alias, span=sp)

        elif data == "module_decl":
            if module is not None:
                raise ValueError(
                    f"Duplicate module declaration at line {sp.start_line}. "
                    f"Previous: '{'.'.join(module.name)}'"
                )
            dotted = _find_child(item, "dotted_name")
            parts = _build_dotted_name_parts(dotted) if dotted else []
            module = ModuleDecl(name=parts, span=sp)

        elif data == "import_decl":
            name_list = _find_child(item, "name_list")
            names = (
                [str(t) for t in name_list.children if isinstance(t, Token)] if name_list else []
            )
            imports.append(ImportDecl(names=names, span=sp))

        elif data == "from_import_decl":
            dotted = _find_child(item, "dotted_name")
            mod_parts = _build_dotted_name_parts(dotted) if dotted else []
            name_list = _find_child(item, "name_list")
            names = (
                [str(t) for t in name_list.children if isinstance(t, Token)] if name_list else []
            )
            imports.append(FromImportDecl(module=mod_parts, names=names, span=sp))

        elif data == "theorem_decl":
            thm = _build_theorem(item)
            if thm.name in seen_decl_names:
                raise ValueError(
                    f"Duplicate declaration '{thm.name}' at line {sp.start_line}. "
                    f"First declared at line {seen_decl_names[thm.name]}"
                )
            seen_decl_names[thm.name] = sp.start_line
            decls.append(thm)

        elif data == "def_decl":
            defn = _build_def(item)
            if defn.name in seen_decl_names:
                raise ValueError(
                    f"Duplicate declaration '{defn.name}' at line {sp.start_line}. "
                    f"First declared at line {seen_decl_names[defn.name]}"
                )
            seen_decl_names[defn.name] = sp.start_line
            decls.append(defn)

    return File(world=world, module=module, imports=imports, decls=decls, span=_span(tree))
