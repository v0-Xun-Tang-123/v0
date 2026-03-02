"""Gap reporter — extract goal + context at sorry sites from Lean output.

Parses v0_gap tactic messages from Lean verification output and produces
a structured gap report matching v0c/gap_report_schema.json.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from v0c.emit.emitter import EmitResult, SourceMapEntry
from v0c.emit.emitter import emit as _emit
from v0c.verify.runner import VerifyResult


@dataclass
class GapEntry:
    """One gap extracted from Lean output."""

    gap_id: str
    step_id: str
    goal: str
    context: list[str]
    source_span: dict[str, int]  # line, col, end_line, end_col
    v0_source: str = ""  # v0 source text at the gap site
    solvability: str = "unknown"  # local_syntax | local_semantic | strategy | unknown
    tactic: str = ""  # tactic name if the gap is a sorry-filled tactic


@dataclass
class GapReport:
    """Structured report of all gaps in a v0 file."""

    file: str
    gaps: list[GapEntry]
    sorry_count: int
    gap_count: int
    degraded: bool = False

    def to_dict(self) -> dict:
        d: dict = {
            "file": self.file,
            "sorry_count": self.sorry_count,
            "gap_count": self.gap_count,
            "gaps": [
                {
                    "gap_id": g.gap_id,
                    "step_id": g.step_id,
                    "goal": g.goal,
                    "context": g.context,
                    "source_span": g.source_span,
                    "v0_source": g.v0_source,
                    "solvability": g.solvability,
                    **({"tactic": g.tactic} if g.tactic else {}),
                }
                for g in self.gaps
            ],
        }
        if self.degraded:
            d["status"] = "draft degraded"
        return d

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


# Pattern: v0_gap_v3|<step_id>|<goal>|[<context_entries>]
# Context entries separated by ||| (triple pipe) to avoid
# conflict with commas in Lean types like ∀ (x : Nat), P x.
# v3 prefix guards against stale .olean files (R2-F1).
# v3 replaces v2's ‡ separator with ASCII |||.
_GAP_MSG_RE = re.compile(r"^v0_gap_v3\|([^|]+)\|([^|]*)\|\[([^\]]*)\]$")
_GAP_MSG_V2_RE = re.compile(r"^v0_gap_v2\|")
_GAP_MSG_V1_RE = re.compile(r"^v0_gap\|")
_CTX_SEP = "|||"

# Warnings for stale tactic output — tracked per-file to avoid
# suppressing warnings when processing multiple files in one process.
_v1_warned_files: set[str] = set()


def _parse_gap_message(
    msg: str,
    *,
    source_file: str = "",
) -> tuple[str, str, list[str]] | None:
    """Parse a v0_gap tactic output message.

    Returns (step_id, goal, context_list) or None if not a gap message.
    Warns if a v1 or v2 (stale .olean) message is detected (once per file).
    """
    stripped = msg.strip()
    m = _GAP_MSG_RE.match(stripped)
    if not m:
        is_stale = _GAP_MSG_V2_RE.match(stripped) or _GAP_MSG_V1_RE.match(stripped)
        if is_stale and source_file not in _v1_warned_files:
            import warnings

            warnings.warn(
                "Detected stale v0_gap message (v1 or v2). "
                "Run 'cd lean && lake build' to rebuild the tactic.",
                stacklevel=2,
            )
            _v1_warned_files.add(source_file)
        return None
    step_id = m.group(1)
    goal = m.group(2)
    ctx_str = m.group(3).strip()
    context = [e.strip() for e in ctx_str.split(_CTX_SEP) if e.strip()] if ctx_str else []
    return step_id, goal, context


def _build_source_index(source_map: list[SourceMapEntry]) -> dict[str, list[SourceMapEntry]]:
    """Build a step_id → entries index for O(1) lookup."""
    index: dict[str, list[SourceMapEntry]] = {}
    for e in source_map:
        index.setdefault(e.step_id, []).append(e)
    return index


def _find_source_span(
    step_id: str,
    source_index: dict[str, list[SourceMapEntry]],
    lean_line: int = 0,
) -> dict[str, int]:
    """Find the v0 source span for a step_id from the source map index.

    When multiple entries share the same step_id (duplicate labels across
    theorems), uses lean_line to pick the nearest source map entry.
    """
    matches = source_index.get(step_id)
    if not matches:
        return {"line": 0, "col": 0, "end_line": 0, "end_col": 0}
    if len(matches) == 1 or lean_line == 0:
        entry = matches[0]
    else:
        entry = min(matches, key=lambda e: abs(e.lean_line - lean_line))
    sp = entry.v0_span
    return {
        "line": sp.start_line,
        "col": sp.start_col,
        "end_line": sp.end_line,
        "end_col": sp.end_col,
    }


def _extract_v0_source(v0_lines: list[str], span: dict[str, int]) -> str:
    """Extract v0 source text from a span using pre-split lines and column offsets."""
    if not v0_lines or span["line"] == 0:
        return ""
    start = span["line"] - 1
    end = span["end_line"] - 1
    col = span.get("col", 0)
    end_col = span.get("end_col", 0)
    if start < 0 or start >= len(v0_lines):
        return ""
    if start == end:
        line = v0_lines[start]
        if col > 0 or end_col > 0:
            return line[col:end_col].strip() if end_col > col else line[col:].strip()
        return line.strip()
    # Multi-line: use col on first line, end_col on last line
    first = v0_lines[start][col:] if col > 0 else v0_lines[start]
    middle = v0_lines[start + 1 : end] if end > start + 1 else []
    last = v0_lines[end][:end_col] if end_col > 0 and end < len(v0_lines) else v0_lines[end]
    return "\n".join([first, *middle, last]).strip()


def _classify_goal(goal: str) -> tuple[str, str]:
    """Derive solvability and tactic hint from the goal shape.

    Returns (solvability, tactic) where solvability is one of
    local_syntax | local_semantic | strategy, and tactic is a
    suggested tactic name or "".
    """
    stripped = goal.strip()
    if not stripped:
        return ("strategy", "")

    # Structural connectives first (before checking operators inside them)

    # Existential: use
    if stripped.startswith("∃ ") or stripped.startswith("Exists"):
        return ("strategy", "use")

    # Negation / False: by_contra
    if stripped == "False" or stripped.startswith("¬"):
        return ("strategy", "by_contra")

    # Implication: intro
    if " → " in stripped:
        return ("strategy", "intro")

    # Conjunction: constructor / And.intro
    if " ∧ " in stripped:
        return ("strategy", "constructor")

    # Disjunction: left / right
    if " ∨ " in stripped:
        return ("strategy", "left or right")

    # Equality goals: likely ring, norm_num, or simp
    if " = " in stripped:
        # Pure numeric: norm_num
        if all(c in "0123456789+-*/() =" for c in stripped):
            return ("local_semantic", "norm_num")
        return ("local_semantic", "ring")

    # Inequality/ordering goals: linarith
    if any(op in stripped for op in (" ≤ ", " < ", " ≥ ", " > ", " ≠ ")):
        return ("local_semantic", "linarith")

    return ("strategy", "")


def build_gap_report(
    v0_file: str,
    emit_result: EmitResult,
    verify_result: VerifyResult,
    v0_source: str = "",
) -> GapReport:
    """Build a gap report from emit + verify results.

    Args:
        v0_file: path to the original v0 source file
        emit_result: output of emit() with source map
        verify_result: output of verify_lean_file() with messages
        v0_source: original v0 source text for span extraction
    """
    gaps: list[GapEntry] = []
    step_id_counts: dict[str, int] = {}
    source_index = _build_source_index(emit_result.source_map)
    v0_lines = v0_source.splitlines() if v0_source else []

    for msg in verify_result.messages:
        if msg.severity != "information":
            continue
        parsed = _parse_gap_message(msg.message, source_file=str(v0_file))
        if parsed is None:
            continue
        step_id, goal, context = parsed
        count = step_id_counts.get(step_id, 0) + 1
        step_id_counts[step_id] = count
        gap_id = f"gap_{step_id}" if count == 1 else f"gap_{step_id}_{count}"
        span = _find_source_span(step_id, source_index, lean_line=msg.pos_line)
        v0_src = _extract_v0_source(v0_lines, span)
        solvability, tactic = _classify_goal(goal)
        gaps.append(
            GapEntry(
                gap_id=gap_id,
                step_id=step_id,
                goal=goal,
                context=context,
                source_span=span,
                v0_source=v0_src,
                solvability=solvability,
                tactic=tactic,
            )
        )

    return GapReport(
        file=v0_file,
        gaps=gaps,
        sorry_count=verify_result.sorry_count,
        gap_count=len(gaps),
    )


def report_file(
    v0_path: Path,
    lean_workspace: Path,
    *,
    domain: Path | None = None,
    output_path: Path | None = None,
) -> GapReport:
    """Full pipeline: parse v0 file → emit → verify → gap report.

    Args:
        v0_path: path to the v0 source file
        lean_workspace: path to the Lean workspace (with lakefile.lean)
        domain: path to domain manifest YAML (needed for world-using files)
        output_path: if provided, write JSON report here
    """
    import tempfile

    from v0c.ast.builder import build_ast
    from v0c.domain import load_manifest
    from v0c.syntax.parser import parse
    from v0c.verify.runner import verify_lean_file

    source = v0_path.read_text(encoding="utf-8")
    tree = parse(source)
    ast = build_ast(tree)

    manifest = load_manifest(domain) if domain is not None else None
    emit_result = _emit(ast, domain=manifest)

    # Write Lean source to temp dir (not workspace) to avoid leftover files
    with tempfile.TemporaryDirectory() as tmp:
        lean_file = Path(tmp) / f"_gap_{v0_path.stem}.lean"
        lean_file.write_text(emit_result.lean_source, encoding="utf-8")
        vr = verify_lean_file(lean_file, workspace=lean_workspace)

    report = build_gap_report(str(v0_path), emit_result, vr, v0_source=source)

    if output_path is not None:
        # Atomic write: temp file then rename to avoid corruption under concurrency
        tmp_out = output_path.with_suffix(".tmp")
        tmp_out.write_text(report.to_json(), encoding="utf-8")
        tmp_out.replace(output_path)

    return report
