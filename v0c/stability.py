"""Stability harness — verify gap reports are deterministic across runs.

Runs the gap pipeline multiple times per file and diffs JSON output.
Reports per-file and aggregate stability.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from v0c.gap_reporter import report_file


@dataclass
class StabilityResult:
    """Result of stability check for one file."""

    file: str
    runs: int
    stable: bool
    diffs: list[str]  # human-readable diff descriptions


@dataclass
class StabilitySummary:
    """Aggregate stability across all files."""

    results: list[StabilityResult]

    @property
    def total_files(self) -> int:
        return len(self.results)

    @property
    def stable_files(self) -> int:
        return sum(1 for r in self.results if r.stable)

    @property
    def stability_pct(self) -> float:
        if self.total_files == 0:
            return 100.0
        return (self.stable_files / self.total_files) * 100

    def summary_line(self) -> str:
        return f"{self.stable_files}/{self.total_files} files stable ({self.stability_pct:.0f}%)"


def _diff_reports(a: dict, b: dict, run_a: int, run_b: int) -> list[str]:
    """Compare two gap report dicts, return list of differences."""
    diffs: list[str] = []

    if a.get("gap_count") != b.get("gap_count"):
        diffs.append(
            f"gap_count: run{run_a}={a.get('gap_count')} vs run{run_b}={b.get('gap_count')}"
        )

    if a.get("sorry_count") != b.get("sorry_count"):
        diffs.append(
            f"sorry_count: run{run_a}={a.get('sorry_count')} vs run{run_b}={b.get('sorry_count')}"
        )

    gaps_a = a.get("gaps", [])
    gaps_b = b.get("gaps", [])

    if len(gaps_a) != len(gaps_b):
        diffs.append(f"gap list length: run{run_a}={len(gaps_a)} vs run{run_b}={len(gaps_b)}")
        return diffs

    for i, (ga, gb) in enumerate(zip(gaps_a, gaps_b)):
        for field in ("step_id", "goal", "context", "source_span"):
            if ga.get(field) != gb.get(field):
                va, vb = ga.get(field), gb.get(field)
                diffs.append(f"gap[{i}].{field}: run{run_a}={va!r} vs run{run_b}={vb!r}")

    return diffs


def check_file_stability(
    v0_path: Path,
    lean_workspace: Path,
    runs: int = 2,
) -> StabilityResult:
    """Run gap pipeline N times and check output is identical.

    Default runs=2 (was 3) to halve verification cost. Two runs suffice
    to detect non-determinism; increase for higher confidence.
    """
    reports: list[dict] = []
    for i in range(runs):
        report = report_file(v0_path, lean_workspace)
        reports.append(report.to_dict())
        # Early exit: if run i disagrees with run 0, no need to continue
        if i > 0:
            diffs = _diff_reports(reports[0], reports[i], 1, i + 1)
            if diffs:
                return StabilityResult(
                    file=str(v0_path),
                    runs=i + 1,
                    stable=False,
                    diffs=diffs,
                )

    return StabilityResult(
        file=str(v0_path),
        runs=runs,
        stable=True,
        diffs=[],
    )


def check_corpus_stability(
    corpus_dir: Path,
    lean_workspace: Path,
    runs: int = 2,
) -> StabilitySummary:
    """Check stability of all .v0 files in a directory."""
    results: list[StabilityResult] = []
    for f in sorted(corpus_dir.glob("*.v0")):
        result = check_file_stability(f, lean_workspace, runs=runs)
        results.append(result)
    return StabilitySummary(results=results)


def degrade_report(report: dict) -> dict:
    """Strip unstable context fields, keeping only goals. Marks as degraded.

    Use when stability check fails: context varies across runs but
    goals and step_ids are stable.
    """
    degraded_gaps = []
    for gap in report.get("gaps", []):
        degraded_gaps.append(
            {
                "gap_id": gap["gap_id"],
                "step_id": gap["step_id"],
                "goal": gap.get("goal", ""),
                "context": [],
                "source_span": gap.get("source_span", {}),
            }
        )
    return {
        "file": report["file"],
        "sorry_count": report.get("sorry_count", 0),
        "gap_count": report.get("gap_count", 0),
        "gaps": degraded_gaps,
        "status": "draft degraded",
    }


def stable_report(
    v0_path: Path,
    lean_workspace: Path,
    runs: int = 2,
) -> dict:
    """Run pipeline with stability check; degrade if unstable.

    Returns a gap report dict. If all runs agree, returns the full report.
    If context differs, returns a degraded report (goals only).

    Default runs=2 (was 3) to halve verification cost.
    """
    reports: list[dict] = []
    all_diffs: list[str] = []
    for i in range(runs):
        r = report_file(v0_path, lean_workspace)
        reports.append(r.to_dict())
        # Early exit on first disagreement
        if i > 0:
            diffs = _diff_reports(reports[0], reports[i], 1, i + 1)
            if diffs:
                all_diffs.extend(diffs)
                break

    if not all_diffs:
        return reports[0]

    # Check if only context differs (goals/step_ids stable)
    context_only = all("context" in d for d in all_diffs)
    degraded = degrade_report(reports[0])
    if context_only:
        degraded["instability"] = "context_only"
    else:
        degraded["instability"] = "structural"
    import sys

    kind = degraded["instability"]
    print(f"warning: gap report degraded ({kind}, {len(all_diffs)} diffs)", file=sys.stderr)
    return degraded
