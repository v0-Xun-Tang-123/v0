"""Source map file I/O — write and read source maps as JSON.

A source map records which Lean output lines correspond to which v0 proof steps.
Format: list of {lean_line, step_id, v0_span: {start_line, start_col, end_line, end_col}}.
"""

from __future__ import annotations

import json
from pathlib import Path

from v0c.emit.emitter import SourceMapEntry


def write_source_map(entries: list[SourceMapEntry], path: Path) -> None:
    """Write source map entries to a JSON file."""
    data = []
    for e in entries:
        entry: dict = {
            "lean_line": e.lean_line,
            "step_id": e.step_id,
            "v0_span": {
                "start_line": e.v0_span.start_line,
                "start_col": e.v0_span.start_col,
                "end_line": e.v0_span.end_line,
                "end_col": e.v0_span.end_col,
            },
        }
        if e.kind:
            entry["kind"] = e.kind
        data.append(entry)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def read_source_map(path: Path) -> list[SourceMapEntry]:
    """Read source map entries from a JSON file."""
    from v0c.ast.nodes import SourceSpan

    data = json.loads(path.read_text(encoding="utf-8"))
    return [
        SourceMapEntry(
            lean_line=entry["lean_line"],
            step_id=entry["step_id"],
            v0_span=SourceSpan(
                start_line=entry["v0_span"]["start_line"],
                start_col=entry["v0_span"]["start_col"],
                end_line=entry["v0_span"]["end_line"],
                end_col=entry["v0_span"]["end_col"],
            ),
            kind=entry.get("kind", ""),
        )
        for entry in data
    ]
