"""Benchmark runner — verify v0 theorems and produce bench_report.md.

Usage:
    python -m v0c.bench                          # all corpus examples
    python -m v0c.bench tests/corpus/examples/T7_unique_limit.v0
    python -m v0c.bench --report bench_report.md # custom output path
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from v0c.ast.builder import build_ast
from v0c.ast.nodes import LeanEscapeStmt
from v0c.diagnostics.mapper import map_errors
from v0c.domain import DomainManifest
from v0c.emit.emitter import emit
from v0c.syntax.parser import parse
from v0c.verify.runner import verify_lean_file

LEAN_DIR = Path(__file__).parent.parent / "lean"
CORPUS_DIR = Path(__file__).parent.parent / "tests" / "corpus" / "examples"
DOMAIN_PATH = Path(__file__).parent.parent / "analysis101.domain.yaml"


@dataclass
class TheoremResult:
    """Result of benchmarking one v0 theorem file."""

    path: str
    name: str
    stage: str  # "pass", "parse", "emit", "verify"
    sorry_count: int
    escape_count: int
    error_categories: dict[str, int]  # ErrorCategory name → count
    strict: bool  # sorry_count == 0 and escape_count == 0
    elapsed_s: float
    errors: list[str]  # error message strings


def _count_escapes(stmts: list) -> int:
    """Count LeanEscapeStmt nodes in a statement list, recursing into blocks."""
    from v0c.ast.nodes import (
        ByCasesStmt,
        CasesBranchStmt,
        CasesDestructStmt,
        HaveBlockStmt,
        InductionStmt,
        ShowBlockStmt,
        SufficesAnonStmt,
        SufficesNamedStmt,
    )

    count = 0
    for s in stmts:
        if isinstance(s, LeanEscapeStmt):
            count += 1
        # Statements with a single proof block
        if isinstance(s, (HaveBlockStmt, ShowBlockStmt, SufficesNamedStmt, SufficesAnonStmt)):
            count += _count_escapes(s.proof)
        # ByCases: then_proof + optional else_proof
        elif isinstance(s, ByCasesStmt):
            count += _count_escapes(s.then_proof)
            if s.else_proof:
                count += _count_escapes(s.else_proof)
        # CasesDestruct: single proof block
        elif isinstance(s, CasesDestructStmt):
            count += _count_escapes(s.proof)
        # CasesBranch / Induction: branches with proof lists
        elif isinstance(s, (CasesBranchStmt, InductionStmt)):
            for branch in s.branches:
                count += _count_escapes(branch.proof)
    return count


def run_theorem(
    v0_path: Path,
    *,
    workspace: Path = LEAN_DIR,
    domain: DomainManifest | None = None,
    tmp_dir: Path | None = None,
) -> TheoremResult:
    """Run a single v0 file through parse → emit → verify with diagnostics."""
    t0 = time.monotonic()
    name = v0_path.stem
    source = v0_path.read_text(encoding="utf-8")

    # Parse
    try:
        tree = parse(source)
        ast = build_ast(tree)
    except Exception as e:
        return TheoremResult(
            path=str(v0_path),
            name=name,
            stage="parse",
            sorry_count=0,
            escape_count=0,
            error_categories={},
            strict=False,
            elapsed_s=time.monotonic() - t0,
            errors=[f"{type(e).__name__}: {e}"],
        )

    from v0c.ast.nodes import DefDecl, TheoremDecl

    all_stmts: list = []
    for decl in ast.decls:
        if isinstance(decl, TheoremDecl):
            all_stmts.extend(decl.proof)
        elif isinstance(decl, DefDecl) and isinstance(decl.body, list):
            all_stmts.extend(decl.body)
    escape_count = _count_escapes(all_stmts)

    # Emit
    try:
        result = emit(ast, domain=domain)
    except Exception as e:
        return TheoremResult(
            path=str(v0_path),
            name=name,
            stage="emit",
            sorry_count=0,
            escape_count=escape_count,
            error_categories={},
            strict=False,
            elapsed_s=time.monotonic() - t0,
            errors=[f"{type(e).__name__}: {e}"],
        )

    # Verify
    _cleanup_tmp = False
    if tmp_dir is None:
        import tempfile

        tmp_dir = Path(tempfile.mkdtemp())
        _cleanup_tmp = True

    lean_file = tmp_dir / f"{name}.lean"
    lean_file.write_text(result.lean_source, encoding="utf-8")
    vr = verify_lean_file(lean_file, workspace=workspace)

    if _cleanup_tmp:
        import shutil

        shutil.rmtree(tmp_dir, ignore_errors=True)

    # Categorize errors
    cats: dict[str, int] = {}
    if vr.error_count > 0:
        diags = map_errors(
            vr, result.source_map, unresolved_names=result.unresolved_names, domain=domain
        )
        for d in diags:
            key = d.category.name
            cats[key] = cats.get(key, 0) + 1

    stage = "pass" if vr.success else "verify"
    strict = vr.success and vr.sorry_count == 0 and escape_count == 0

    return TheoremResult(
        path=str(v0_path),
        name=name,
        stage=stage,
        sorry_count=vr.sorry_count,
        escape_count=escape_count,
        error_categories=cats,
        strict=strict,
        elapsed_s=time.monotonic() - t0,
        errors=[m.message for m in vr.messages if m.severity == "error"],
    )


def write_report(results: list[TheoremResult], out: Path) -> None:
    """Write bench_report.md."""
    lines = ["# Benchmark Report\n"]

    # Summary table
    total = len(results)
    passing = sum(1 for r in results if r.stage == "pass")
    strict = sum(1 for r in results if r.strict)
    total_sorry = sum(r.sorry_count for r in results)
    total_escape = sum(r.escape_count for r in results)

    lines.append(f"**{passing}/{total} passing, {strict}/{total} strict mode**\n")
    lines.append(f"Total sorry: {total_sorry}, total escape hatches: {total_escape}\n")
    lines.append("")

    # Per-theorem table
    lines.append("| Theorem | Stage | Sorry | Escape | Strict | Time |")
    lines.append("|---------|-------|-------|--------|--------|------|")
    for r in results:
        icon = "PASS" if r.stage == "pass" else f"FAIL({r.stage})"
        strict_s = "yes" if r.strict else "no"
        lines.append(
            f"| {r.name} | {icon} | {r.sorry_count} | "
            f"{r.escape_count} | {strict_s} | {r.elapsed_s:.1f}s |"
        )
    lines.append("")

    # Error breakdown (if any failures)
    failed = [r for r in results if r.stage != "pass"]
    if failed:
        lines.append("## Failures\n")
        for r in failed:
            lines.append(f"### {r.name} — {r.stage}\n")
            if r.error_categories:
                for cat, count in sorted(r.error_categories.items()):
                    lines.append(f"- {cat}: {count}")
                lines.append("")
            for err in r.errors[:5]:
                lines.append(f"```\n{err}\n```\n")

    # Atomic write
    tmp = out.with_suffix(".tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8")
    tmp.replace(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="v0c.bench",
        description="Benchmark runner for v0 theorems",
    )
    parser.add_argument(
        "files",
        nargs="*",
        type=Path,
        help="v0 files to benchmark (default: all corpus examples)",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("bench_report.md"),
        help="Output report path (default: bench_report.md)",
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=LEAN_DIR,
        help="Lake workspace",
    )
    args = parser.parse_args(argv)

    # Default: all .v0 files in corpus examples
    files = args.files
    if not files:
        files = sorted(CORPUS_DIR.glob("*.v0"))
    if not files:
        print("No v0 files found.", file=sys.stderr)
        return 1

    # Load domain manifest once for all theorems
    from v0c.domain import load_manifest

    domain = load_manifest(DOMAIN_PATH) if DOMAIN_PATH.exists() else None

    print(f"Benchmarking {len(files)} file(s)...")
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for f in files:
            r = run_theorem(f, workspace=args.workspace, domain=domain, tmp_dir=tmp_dir)
            status = "PASS" if r.stage == "pass" else f"FAIL({r.stage})"
            strict_s = " [strict]" if r.strict else ""
            print(
                f"  {r.name}: {status} (sorry={r.sorry_count}, escape={r.escape_count}){strict_s}"
            )
            results.append(r)

    write_report(results, args.report)
    print(f"\nReport written to {args.report}")

    # Exit 1 if any theorem failed
    if any(r.stage != "pass" for r in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
