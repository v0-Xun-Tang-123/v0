"""Error mapper — Lean diagnostics + source map → v0 diagnostics.

Takes Lean JSON errors (with line/col positions) and a source map
(Lean lines → v0 step IDs), and produces localized v0 diagnostics
with error categories and human-readable messages.
"""

from __future__ import annotations

import enum
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from v0c.ast.nodes import SourceSpan
from v0c.emit.emitter import SourceMapEntry
from v0c.verify.runner import LeanMessage, VerifyResult

if TYPE_CHECKING:
    from v0c.domain import DomainManifest


class ErrorCategory(enum.Enum):
    TYPE_ERROR = "type_error"
    MISSING_LEMMA = "missing_lemma"
    REWRITE_FAIL = "rewrite_fail"
    TACTIC_FAIL = "tactic_fail"
    UNKNOWN_DOMAIN_NAME = "unknown_domain_name"
    BRIDGE_MISMATCH = "bridge_mismatch"
    MISSING_IMPORT = "missing_import"
    UNKNOWN = "unknown"


class Solvability(enum.Enum):
    """How fixable is this error?"""

    LOCAL_SYNTAX = "local_syntax"  # Fix the text on this line
    LOCAL_SEMANTIC = "local_semantic"  # Fix this expression / add annotation
    STRATEGY = "strategy"  # Try a different proof plan
    UNKNOWN = "unknown"


# Category → solvability mapping + short human-friendly template
_CATEGORY_INFO: dict[ErrorCategory, tuple[Solvability, str]] = {
    ErrorCategory.MISSING_LEMMA: (
        Solvability.LOCAL_SYNTAX,
        "Unknown name. Check spelling or import.",
    ),
    ErrorCategory.TYPE_ERROR: (
        Solvability.LOCAL_SEMANTIC,
        "Type mismatch. The expression doesn't match what's expected here.",
    ),
    ErrorCategory.REWRITE_FAIL: (
        Solvability.LOCAL_SEMANTIC,
        "Rewrite failed. The pattern wasn't found in the goal.",
    ),
    ErrorCategory.TACTIC_FAIL: (
        Solvability.STRATEGY,
        "Tactic couldn't finish the proof. A different approach may be needed.",
    ),
    ErrorCategory.UNKNOWN_DOMAIN_NAME: (
        Solvability.LOCAL_SYNTAX,
        "Unknown name in domain library. Check spelling.",
    ),
    ErrorCategory.BRIDGE_MISMATCH: (
        Solvability.LOCAL_SEMANTIC,
        "Type doesn't match the expected form for this concept.",
    ),
    ErrorCategory.MISSING_IMPORT: (
        Solvability.LOCAL_SYNTAX,
        "This concept requires a `world` declaration.",
    ),
    ErrorCategory.UNKNOWN: (
        Solvability.UNKNOWN,
        "I don't recognize this Lean error yet. See details below.",
    ),
}


_UNKNOWN_ID_RE = re.compile(r"unknown (?:identifier|constant) '([^']+)'")

# Extraction patterns for enriched short messages
_UNSOLVED_GOAL_RE = re.compile(r"unsolved goals\n(?:.*\n)*?⊢ (.+)", re.MULTILINE)
_TYPE_MISMATCH_EXPECTED_GOT_RE = re.compile(
    r"type mismatch.*?(?:expected|but is expected to have type)\s*\n\s*(.+?)(?:\n|$)",
    re.DOTALL | re.IGNORECASE,
)
_TYPE_MISMATCH_HAS_TYPE_RE = re.compile(r"has type\s*\n\s*(.+?)(?:\n|$)", re.IGNORECASE)
_REWRITE_PATTERN_RE = re.compile(
    r"did not find instance of the pattern\s*\n\s*(.+?)(?:\n|$)", re.IGNORECASE
)


@dataclass
class V0Diagnostic:
    step_id: str | None
    category: ErrorCategory
    message: str  # raw Lean message (detail layer)
    v0_span: SourceSpan | None
    lean_pos: tuple[int, int]  # (line, col) in Lean output
    suggestions: list[str] | None = None  # fuzzy match suggestions

    @property
    def solvability(self) -> Solvability:
        """Solvability signal for this error category."""
        return _CATEGORY_INFO[self.category][0]

    @property
    def short_message(self) -> str:
        """One-line human-friendly message, enriched with extracted details."""
        base = _CATEGORY_INFO[self.category][1]
        if self.suggestions:
            return f"{base} Did you mean: {', '.join(self.suggestions)}?"
        detail = _extract_detail(self.category, self.message)
        if detail:
            return f"{base} {detail}"
        return base

    def to_dict(self) -> dict:
        """Serialize to JSON-friendly dict."""
        d: dict = {
            "category": self.category.value,
            "solvability": self.solvability.value,
            "short_message": self.short_message,
            "message": self.message,
            "lean_pos": {"line": self.lean_pos[0], "col": self.lean_pos[1]},
        }
        if self.step_id is not None:
            d["step_id"] = self.step_id
        if self.v0_span is not None:
            d["v0_span"] = {
                "line": self.v0_span.start_line,
                "col": self.v0_span.start_col,
                "end_line": self.v0_span.end_line,
                "end_col": self.v0_span.end_col,
            }
        if self.suggestions:
            d["suggestions"] = self.suggestions
        return d


def map_errors(
    result: VerifyResult,
    source_map: list[SourceMapEntry],
    *,
    unresolved_names: frozenset[str] | None = None,
    domain: DomainManifest | None = None,
) -> list[V0Diagnostic]:
    """Map Lean verification errors to v0 diagnostics.

    Only processes error-severity messages. Warnings (including sorry)
    are skipped — they're tracked separately by VerifyResult properties.
    """
    diags: list[V0Diagnostic] = []
    lean_lines = [e.lean_line for e in source_map]
    for msg in result.messages:
        if msg.severity != "error":
            continue
        diag = _map_single(msg, source_map, lean_lines, unresolved_names, domain)
        diags.append(diag)
    return diags


def _map_single(
    msg: LeanMessage,
    source_map: list[SourceMapEntry],
    lean_lines: list[int],
    unresolved_names: frozenset[str] | None = None,
    domain: DomainManifest | None = None,
) -> V0Diagnostic:
    """Map one Lean error to a v0 diagnostic."""
    category = _classify(msg.message)
    category = _refine_category(category, msg.message, unresolved_names, domain)
    message = msg.message

    # Fuzzy suggestions for unknown domain names
    suggestions = None
    if category == ErrorCategory.UNKNOWN_DOMAIN_NAME and domain is not None:
        m = _UNKNOWN_ID_RE.search(msg.message)
        if m:
            ident = m.group(1).rsplit(".", 1)[-1]
            suggestions = domain.fuzzy_match(ident) or None

    # Unpositioned diagnostics (pos_line <= 0) cannot be localized
    if msg.pos_line <= 0:
        return V0Diagnostic(
            step_id=None,
            category=category,
            message=message,
            v0_span=None,
            lean_pos=(msg.pos_line, msg.pos_col),
            suggestions=suggestions,
        )

    entry = _find_nearest_entry(msg.pos_line, source_map, lean_lines)

    if entry is not None:
        if entry.kind == "lean_escape":
            message = f"{msg.message} (inside lean block)"
        return V0Diagnostic(
            step_id=entry.step_id,
            category=category,
            message=message,
            v0_span=entry.v0_span,
            lean_pos=(msg.pos_line, msg.pos_col),
            suggestions=suggestions,
        )

    return V0Diagnostic(
        step_id=None,
        category=category,
        message=message,
        v0_span=None,
        lean_pos=(msg.pos_line, msg.pos_col),
        suggestions=suggestions,
    )


_MAX_DISTANCE = 15  # lines — beyond this, treat as unmapped


def _find_nearest_entry(
    lean_line: int,
    source_map: list[SourceMapEntry],
    lean_lines: list[int],
) -> SourceMapEntry | None:
    """Find the most recent source map entry at or before the given Lean line.

    Directional: only looks backward (entry.lean_line <= lean_line).
    Lean errors propagate forward from the tactic that caused them,
    so the responsible step is always at or before the error line.

    Falls back to nearest-forward within _MAX_DISTANCE if no backward
    entry exists (e.g., errors in the theorem header).

    Uses bisect for O(log n) lookup. Source map entries are emitted in
    lean_line order by the emitter, so the list is already sorted.
    The lean_lines list is pre-extracted by map_errors to avoid O(E*S).

    Returns None if no entry is within _MAX_DISTANCE lines.
    """
    if not source_map:
        return None

    import bisect

    idx = bisect.bisect_right(lean_lines, lean_line)

    # Best backward: entry at idx-1 has lean_line <= lean_line
    best_back: SourceMapEntry | None = None
    if idx > 0:
        candidate = source_map[idx - 1]
        if lean_line - candidate.lean_line <= _MAX_DISTANCE:
            best_back = candidate

    if best_back is not None:
        return best_back

    # Fallback: nearest forward within _MAX_DISTANCE
    if idx < len(source_map):
        candidate = source_map[idx]
        if candidate.lean_line - lean_line <= _MAX_DISTANCE:
            return candidate

    return None


def _classify(message: str) -> ErrorCategory:
    """Classify a Lean error message into a v0 error category."""
    msg_lower = message.lower()

    if "unknown identifier" in msg_lower or "unknown constant" in msg_lower:
        return ErrorCategory.MISSING_LEMMA

    if "rewrite" in msg_lower and ("failed" in msg_lower or "invalid rewrite" in msg_lower):
        return ErrorCategory.REWRITE_FAIL

    if any(
        phrase in msg_lower
        for phrase in (
            "type mismatch",
            "has type",
            "expected type",
            "failed to synthesize",
            "could not unify",
        )
    ):
        return ErrorCategory.TYPE_ERROR

    # Tactic failures: simp, omega, ring, linarith, rfl, decide, norm_num, etc.
    if any(
        phrase in msg_lower
        for phrase in (
            "unsolved goals",
            "could not prove",
            "tactic failed",
            "made no progress",  # simp: "`simp` made no progress"
            "is false",  # decide: "proved that ... is false"
        )
    ):
        return ErrorCategory.TACTIC_FAIL

    # Lean 4 generic tactic failure: "Tactic `foo` failed"
    if "tactic" in msg_lower and "failed" in msg_lower:
        return ErrorCategory.TACTIC_FAIL

    return ErrorCategory.UNKNOWN


def _refine_category(
    category: ErrorCategory,
    message: str,
    unresolved_names: frozenset[str] | None,
    domain: DomainManifest | None,
) -> ErrorCategory:
    """Refine a generic category using domain context.

    Promotes MISSING_LEMMA → UNKNOWN_DOMAIN_NAME when the identifier
    was tracked as unresolved by the emitter. Promotes TYPE_ERROR →
    BRIDGE_MISMATCH when the error involves a known bridge entry.
    """
    # Unresolved domain name: "unknown identifier 'foo'" where foo
    # was emitted as a bare name after failing domain lookup
    if category == ErrorCategory.MISSING_LEMMA and unresolved_names:
        m = _UNKNOWN_ID_RE.search(message)
        if m:
            ident = m.group(1)
            bare = ident.rsplit(".", 1)[-1]
            if ident in unresolved_names or bare in unresolved_names:
                return ErrorCategory.UNKNOWN_DOMAIN_NAME

    # Bridge mismatch: type error involving a bridge entry's lemma or name
    if category == ErrorCategory.TYPE_ERROR and domain is not None:
        bridge_re = _get_bridge_regex(domain)
        if bridge_re is not None and bridge_re.search(message.lower()):
            return ErrorCategory.BRIDGE_MISMATCH

    return category


def _extract_detail(category: ErrorCategory, message: str) -> str:
    """Extract a useful detail fragment from the raw Lean message.

    Returns a short string to append to the base short_message, or "".
    """
    if category == ErrorCategory.TACTIC_FAIL:
        m = _UNSOLVED_GOAL_RE.search(message)
        if m:
            goal = m.group(1).strip()
            if len(goal) > 80:
                goal = goal[:77] + "..."
            return f"Goal: {goal}"
        return ""

    if category == ErrorCategory.TYPE_ERROR:
        # Try "has type X ... but expected Y" format
        m_has = _TYPE_MISMATCH_HAS_TYPE_RE.search(message)
        m_exp = _TYPE_MISMATCH_EXPECTED_GOT_RE.search(message)
        if m_has and m_exp:
            got = m_has.group(1).strip()
            expected = m_exp.group(1).strip()
            if len(got) > 40:
                got = got[:37] + "..."
            if len(expected) > 40:
                expected = expected[:37] + "..."
            return f"Expected: {expected}, got: {got}"
        return ""

    if category == ErrorCategory.REWRITE_FAIL:
        m = _REWRITE_PATTERN_RE.search(message)
        if m:
            pattern = m.group(1).strip()
            if len(pattern) > 60:
                pattern = pattern[:57] + "..."
            return f"Pattern: {pattern}"
        return ""

    return ""


_bridge_regex_cache: dict[tuple[str, str, int, int], re.Pattern[str] | None] = {}


def _get_bridge_regex(domain: DomainManifest) -> re.Pattern[str] | None:
    """Return compiled regex matching any bridge name, cached by stable domain identity."""
    key = (domain.mathlib_tag, domain.lean_toolchain, domain.version, len(domain.entries))
    if key in _bridge_regex_cache:
        return _bridge_regex_cache[key]
    names: set[str] = set()
    for entry in domain.entries:
        if entry.mapping != "bridge":
            continue
        names.add(re.escape(entry.v0_name.lower()))
        if entry.bridge_lemma:
            names.add(re.escape(entry.bridge_lemma.lower()))
    pattern = re.compile("|".join(sorted(names))) if names else None
    _bridge_regex_cache[key] = pattern
    return pattern
