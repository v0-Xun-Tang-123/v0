"""v0 parser — Lark LALR(1) grammar + indentation handling."""

from __future__ import annotations

import pathlib
from typing import Any

from lark import Lark, Tree
from lark.indenter import Indenter

_GRAMMAR_PATH = pathlib.Path(__file__).parent / "grammar.lark"


class V0Indenter(Indenter):
    """Python-style indentation post-lexer for v0."""

    NL_type = "_NL"
    OPEN_PAREN_types = ["LPAR", "LSQB", "LBRACE"]
    CLOSE_PAREN_types = ["RPAR", "RSQB", "RBRACE"]
    INDENT_type = "_INDENT"
    DEDENT_type = "_DEDENT"
    tab_len = 4  # treat tabs as 4 spaces


def _build_parser() -> Lark:
    """Build the Lark parser from the grammar file."""
    grammar_text = _GRAMMAR_PATH.read_text(encoding="utf-8")
    return Lark(
        grammar_text,
        parser="lalr",
        postlex=V0Indenter(),
        propagate_positions=True,  # attach line/col to every node
        maybe_placeholders=False,
    )


# Module-level singleton (rebuilt on grammar change via import)
_parser: Lark | None = None


def _get_parser() -> Lark:
    global _parser
    if _parser is None:
        _parser = _build_parser()
    return _parser


def parse(source: str) -> Tree[Any]:
    """Parse v0 source code, return Lark parse tree.

    Args:
        source: v0 source text (must end with newline).

    Returns:
        Lark Tree with position annotations on every node.

    Raises:
        lark.exceptions.LarkError: on parse failure.
    """
    # Ensure trailing newline (required by indenter)
    if not source.endswith("\n"):
        source += "\n"
    return _get_parser().parse(source)


def parse_file(path: str | pathlib.Path) -> Tree[Any]:
    """Parse a .v0 file from disk."""
    return parse(pathlib.Path(path).read_text(encoding="utf-8"))
