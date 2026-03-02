"""Batch pipeline runner — compile and optionally verify multiple v0 files.

Usage:
    python -m v0c.batch tests/corpus/snippets/verify_*.v0
    python -m v0c.batch tests/corpus/failing/*.v0 --verify
    python -m v0c.batch tests/corpus/failing/*.v0 --verify --json
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from v0c.ast.builder import build_ast
from v0c.emit.emitter import emit
from v0c.sourcemap.writer import write_source_map
from v0c.syntax.parser import parse
from v0c.verify.runner import VerifyCache, cached_verify_lean_file, verify_lean_file
from v0c.verify.server import LeanServer

LEAN_DIR = Path(__file__).parent.parent / "lean"


@dataclass
class FileResult:
    """Result of running one v0 file through the pipeline."""

    path: str
    parse_ok: bool
    parse_error: str
    emit_ok: bool
    lean_source: str
    source_map_count: int
    verify_ok: bool | None  # None if verification not requested
    error_count: int
    warning_count: int
    sorry_count: int
    errors: list[dict]  # [{severity, pos_line, pos_col, message, kind}]


def run_file(
    v0_path: Path,
    *,
    verify: bool = False,
    workspace: Path = LEAN_DIR,
    tmp_dir: Path | None = None,
    timeout: float = 60.0,
    cache: VerifyCache | None = None,
    server: LeanServer | None = None,
) -> FileResult:
    """Run a single v0 file through parse → emit → (optionally) verify."""
    source = v0_path.read_text(encoding="utf-8")

    # Parse
    try:
        tree = parse(source)
        ast = build_ast(tree)
    except Exception as e:
        return FileResult(
            path=str(v0_path),
            parse_ok=False,
            parse_error=f"{type(e).__name__}: {e}",
            emit_ok=False,
            lean_source="",
            source_map_count=0,
            verify_ok=None,
            error_count=0,
            warning_count=0,
            sorry_count=0,
            errors=[],
        )

    # Emit
    try:
        result = emit(ast)
    except Exception as e:
        return FileResult(
            path=str(v0_path),
            parse_ok=True,
            parse_error="",
            emit_ok=False,
            lean_source="",
            source_map_count=0,
            verify_ok=None,
            error_count=0,
            warning_count=0,
            sorry_count=0,
            errors=[
                {
                    "severity": "error",
                    "pos_line": 0,
                    "pos_col": 0,
                    "message": str(e),
                    "kind": "emit",
                }
            ],
        )

    if not verify:
        return FileResult(
            path=str(v0_path),
            parse_ok=True,
            parse_error="",
            emit_ok=True,
            lean_source=result.lean_source,
            source_map_count=len(result.source_map),
            verify_ok=None,
            error_count=0,
            warning_count=0,
            sorry_count=0,
            errors=[],
        )

    # Verify — pick the fastest available method
    if server is not None:
        # Persistent server: verify source directly, no temp file needed
        vr = server.verify(result.lean_source, timeout=timeout)
    else:
        # File-based verification: write to temp file
        _cleanup_tmp = False
        if tmp_dir is None:
            tmp_dir = Path(tempfile.mkdtemp())
            _cleanup_tmp = True

        import hashlib

        path_hash = hashlib.md5(str(v0_path.resolve()).encode()).hexdigest()[:8]  # noqa: S324
        safe_stem = f"{v0_path.stem}_{path_hash}"
        lean_file = tmp_dir / f"{safe_stem}.lean"
        lean_file.write_text(result.lean_source, encoding="utf-8")
        smap_file = tmp_dir / f"{safe_stem}.sourcemap.json"
        write_source_map(result.source_map, smap_file)

        if cache is not None:
            vr = cached_verify_lean_file(
                lean_file, workspace=workspace, timeout=timeout, cache=cache
            )
        else:
            vr = verify_lean_file(lean_file, workspace=workspace, timeout=timeout)

        if _cleanup_tmp:
            import shutil

            shutil.rmtree(tmp_dir, ignore_errors=True)

    errors = []
    for msg in vr.messages:
        errors.append(
            {
                "severity": msg.severity,
                "pos_line": msg.pos_line,
                "pos_col": msg.pos_col,
                "message": msg.message,
                "kind": msg.kind,
            }
        )

    return FileResult(
        path=str(v0_path),
        parse_ok=True,
        parse_error="",
        emit_ok=True,
        lean_source=result.lean_source,
        source_map_count=len(result.source_map),
        verify_ok=vr.success,
        error_count=vr.error_count,
        warning_count=vr.warning_count,
        sorry_count=vr.sorry_count,
        errors=errors,
    )


def run_batch(
    paths: list[Path],
    *,
    verify: bool = False,
    workspace: Path = LEAN_DIR,
    threads: int = 1,
    timeout: float = 60.0,
    cache: VerifyCache | None = None,
    server: LeanServer | None = None,
) -> list[FileResult]:
    """Run multiple v0 files through the pipeline.

    Args:
        threads: Number of parallel workers (default 1 = sequential).
            Values > 1 use ThreadPoolExecutor for parse+emit parallelism.
        cache: Optional VerifyCache for skipping repeated verifications.
        server: Optional LeanServer for persistent-process verification.
    """
    if threads <= 1 or len(paths) <= 1:
        results = []
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            for p in paths:
                results.append(
                    run_file(
                        p,
                        verify=verify,
                        workspace=workspace,
                        tmp_dir=tmp_dir,
                        timeout=timeout,
                        cache=cache,
                        server=server,
                    )
                )
        return results

    from concurrent.futures import ThreadPoolExecutor

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        def _run_one(p: Path) -> FileResult:
            return run_file(
                p,
                verify=verify,
                workspace=workspace,
                tmp_dir=tmp_dir,
                timeout=timeout,
                cache=cache,
                server=server,
            )

        with ThreadPoolExecutor(max_workers=threads) as pool:
            results = list(pool.map(_run_one, paths))
    return results


def print_summary(results: list[FileResult]) -> None:
    """Print a human-readable summary table."""
    print(f"{'File':<40} {'Parse':>5} {'Emit':>5} {'Verify':>6} {'Errors':>6} {'Sorry':>5}")
    print("-" * 70)
    for r in results:
        name = Path(r.path).name
        if len(name) > 38:
            name = name[:35] + "..."
        parse_s = "OK" if r.parse_ok else "FAIL"
        emit_s = "OK" if r.emit_ok else "FAIL"
        verify_s = "OK" if r.verify_ok else ("FAIL" if r.verify_ok is False else "-")
        line = f"{name:<40} {parse_s:>5} {emit_s:>5} {verify_s:>6}"
        print(f"{line} {r.error_count:>6} {r.sorry_count:>5}")

    # Summary
    total = len(results)
    parse_ok = sum(1 for r in results if r.parse_ok)
    emit_ok = sum(1 for r in results if r.emit_ok)
    verify_ok = sum(1 for r in results if r.verify_ok is True)
    verify_fail = sum(1 for r in results if r.verify_ok is False)
    print("-" * 70)
    print(f"Total: {total} files, {parse_ok} parsed, {emit_ok} emitted", end="")
    if any(r.verify_ok is not None for r in results):
        print(f", {verify_ok} verified, {verify_fail} failed")
    else:
        print()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="v0c.batch",
        description="Batch pipeline runner for v0 files",
    )
    parser.add_argument("files", nargs="+", type=Path, help="v0 files to process")
    parser.add_argument("--verify", action="store_true", help="Run Lean verification")
    parser.add_argument("--workspace", type=Path, default=LEAN_DIR, help="Lake workspace")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of table")
    parser.add_argument("--threads", type=int, default=1, help="Parallel workers (default: 1)")
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="Lean verification timeout in seconds (default: 60)",
    )
    parser.add_argument("--no-cache", action="store_true", help="Disable verification cache")
    parser.add_argument(
        "--server",
        action="store_true",
        help="Use persistent Lean server (faster for multiple files)",
    )
    args = parser.parse_args(argv)

    cache = None
    server = None
    if args.verify:
        if args.server:
            server = LeanServer(args.workspace, timeout=args.timeout)
        elif not args.no_cache:
            cache = VerifyCache(args.workspace)

    try:
        results = run_batch(
            args.files,
            verify=args.verify,
            workspace=args.workspace,
            threads=args.threads,
            timeout=args.timeout,
            cache=cache,
            server=server,
        )
    finally:
        if cache is not None:
            cache.close()
        if server is not None:
            server.close()

    if args.json:
        json.dump([asdict(r) for r in results], sys.stdout, indent=2)
        print()
    else:
        print_summary(results)

    # Exit 1 if any file failed verification (when verify requested)
    if args.verify and any(r.verify_ok is False for r in results):
        return 1
    # Exit 1 if any file failed to parse
    if any(not r.parse_ok for r in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
