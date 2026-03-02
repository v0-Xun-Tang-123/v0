"""v0 compiler CLI — compile v0 files to Lean and optionally verify.

Usage:
    python -m v0c parse input.v0
    python -m v0c compile input.v0 -o output.lean
    python -m v0c compile input.v0 -o output.lean --verify
    python -m v0c compile input.v0 -o output.lean --strict
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from v0c.ast.builder import build_ast
from v0c.diagnostics.mapper import map_errors
from v0c.domain import DomainManifest, load_manifest
from v0c.emit.emitter import emit
from v0c.sourcemap.writer import write_source_map
from v0c.syntax.parser import parse
from v0c.verify.runner import VerifyCache, cached_verify_lean_file, verify_lean_file


def compile_file(
    input_path: Path,
    output_path: Path,
    *,
    workspace: Path | None = None,
    verify: bool = False,
    strict: bool = False,
    domain: Path | None = None,
    timeout: float = 60.0,
    cache: VerifyCache | None = None,
    json_errors: bool = False,
    gap_report: bool = False,
) -> int:
    """Compile a v0 file to Lean.

    Returns 0 on success, 1 on failure.
    """
    # Parse
    source = input_path.read_text(encoding="utf-8")
    try:
        tree = parse(source)
        ast = build_ast(tree)
    except Exception as e:
        if json_errors:
            import json

            print(
                json.dumps(
                    {
                        "success": False,
                        "errors": [
                            {
                                "category": "parse_error",
                                "solvability": "local_syntax",
                                "short_message": f"Parse error: {e}",
                                "message": f"{type(e).__name__}: {e}",
                                "lean_pos": {"line": 0, "col": 0},
                            }
                        ],
                    }
                )
            )
        else:
            print(f"Parse error ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    # Load domain manifest if provided
    manifest: DomainManifest | None = None
    if domain is not None:
        try:
            manifest = load_manifest(domain)
        except Exception as e:
            print(f"Domain manifest error ({type(e).__name__}): {e}", file=sys.stderr)
            return 1

    # Emit
    result = emit(ast, domain=manifest)
    output_path.write_text(result.lean_source, encoding="utf-8")

    # Write source map
    smap_path = output_path.with_suffix(".sourcemap.json")
    write_source_map(result.source_map, smap_path)

    # Count escape hatch usage
    escape_count = sum(1 for e in result.source_map if e.kind == "lean_escape")
    total_steps = len(result.source_map)

    if not verify and not strict:
        escape_note = f", {escape_count} escape(s)" if escape_count else ""
        print(f"Wrote {output_path} ({total_steps} source map entries{escape_note})")
        return 0

    # Verify
    if workspace is None:
        workspace = Path(__file__).parent.parent / "lean"
    if not (workspace / "lakefile.lean").exists():
        print(f"Lake workspace not found at {workspace}", file=sys.stderr)
        return 1

    if cache is not None:
        vr = cached_verify_lean_file(output_path, workspace=workspace, timeout=timeout, cache=cache)
    else:
        vr = verify_lean_file(output_path, workspace=workspace, timeout=timeout)

    if not vr.success:
        diags = map_errors(
            vr,
            result.source_map,
            unresolved_names=result.unresolved_names,
            domain=manifest,
        )
        if json_errors:
            import json

            print(json.dumps({"success": False, "errors": [d.to_dict() for d in diags]}))
        else:
            print(
                f"Lean verification failed ({vr.error_count} errors):",
                file=sys.stderr,
            )
            for d in diags:
                step = f"[{d.step_id}] " if d.step_id else ""
                print(f"  {step}{d.short_message}", file=sys.stderr)
                print(f"    {d.message}", file=sys.stderr)
        return 1

    # Gap report (before strict check so --strict --gap-report still produces output)
    if gap_report and vr.sorry_count == 0:
        print("Gap report: no sorry found, nothing to report.")
    elif gap_report and vr.sorry_count > 0:
        from v0c.gap_reporter import build_gap_report

        report = build_gap_report(str(input_path), result, vr, v0_source=source)
        gap_path = output_path.with_suffix(".gaps.json")
        gap_path.write_text(report.to_json(), encoding="utf-8")
        print(f"Gap report: {gap_path} ({report.gap_count} gaps)")

    if strict and vr.sorry_count > 0:
        print(
            f"Strict mode: {vr.sorry_count} sorry found (not allowed in strict mode)",
            file=sys.stderr,
        )
        return 1

    mode = "strict" if strict else "draft"
    escape_note = f", {escape_count} escape(s)" if escape_count else ""
    print(
        f"OK ({mode}): {output_path} "
        f"({vr.sorry_count} sorry, {vr.warning_count} warnings, "
        f"{total_steps} source map entries{escape_note})"
    )
    return 0


def parse_file_cmd(input_path: Path) -> int:
    """Parse a v0 file and report success/failure.

    Returns 0 on success, 1 on failure.
    """
    source = input_path.read_text(encoding="utf-8")
    try:
        tree = parse(source)
        ast = build_ast(tree)
    except Exception as e:
        print(f"FAIL {input_path} ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    n_decls = len(ast.decls)
    n_imports = len(ast.imports)
    print(f"OK {input_path}: {n_decls} declaration(s), {n_imports} import(s)")
    return 0


def gap_report_cmd(
    input_path: Path,
    *,
    workspace: Path | None = None,
    domain: Path | None = None,
    timeout: float = 60.0,
) -> int:
    """Generate a gap report for a v0 file, printing JSON to stdout.

    Returns 0 on success, 1 on failure.
    """
    from v0c.gap_reporter import report_file

    if workspace is None:
        workspace = Path(__file__).parent.parent / "lean"
    if not (workspace / "lakefile.lean").exists():
        print(f"Lake workspace not found at {workspace}", file=sys.stderr)
        return 1

    if not input_path.exists():
        print(f"File not found: {input_path}", file=sys.stderr)
        return 1

    try:
        report = report_file(input_path, workspace, domain=domain)
    except Exception as e:
        print(f"Gap report error ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    print(report.to_json())
    return 0


def manifest_search_cmd(keyword: str, *, domain: Path | None = None) -> int:
    """Search the domain manifest for entries matching a keyword.

    Returns 0 if matches found, 1 if no matches or error.
    """
    if domain is None:
        # Default manifest location (analysis101.domain.yaml in project root)
        domain = Path(__file__).parent.parent / "analysis101.domain.yaml"
    if not domain.exists():
        print(f"Manifest not found: {domain}", file=sys.stderr)
        return 1

    manifest = load_manifest(domain)
    kw = keyword.lower()
    matches = [
        e
        for e in manifest.entries
        if kw in e.v0_name.lower()
        or kw in e.lean_target.lower()
        or (e.notes and kw in e.notes.lower())
        or (e.call_pattern and kw in e.call_pattern.lower())
    ]

    if not matches:
        # Try fuzzy match
        suggestions = manifest.fuzzy_match(keyword, max_distance=4, top_n=3)
        if suggestions:
            print(f"No exact matches. Did you mean: {', '.join(suggestions)}?")
        else:
            print("No matches found.")
        return 1

    for e in matches:
        pattern = f"  pattern: {e.call_pattern}" if e.call_pattern else ""
        notes = f"  ({e.notes})" if e.notes else ""
        print(f"  {e.v0_name} → {e.lean_target} [{e.mapping}]{pattern}{notes}")
    print(f"\n{len(matches)} match(es)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="v0c", description="v0 compiler")
    sub = parser.add_subparsers(dest="command")

    parse_p = sub.add_parser("parse", help="Parse a v0 file (no emission)")
    parse_p.add_argument("input", type=Path, help="Input .v0 file")

    compile_p = sub.add_parser("compile", help="Compile v0 to Lean")
    compile_p.add_argument("input", type=Path, help="Input .v0 file")
    compile_p.add_argument("-o", "--output", type=Path, help="Output .lean file")
    compile_p.add_argument("--verify", action="store_true", help="Verify with Lean (draft mode)")
    compile_p.add_argument("--strict", action="store_true", help="Verify and reject sorry")
    compile_p.add_argument("--workspace", type=Path, help="Lake workspace directory")
    compile_p.add_argument("--domain", type=Path, help="Domain manifest YAML file")
    compile_p.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="Lean verification timeout in seconds (default: 60)",
    )
    compile_p.add_argument("--no-cache", action="store_true", help="Disable verification cache")
    compile_p.add_argument(
        "--clear-cache", action="store_true", help="Clear verification cache before running"
    )
    compile_p.add_argument(
        "--json-errors", action="store_true", help="Output errors as JSON (machine-readable)"
    )
    compile_p.add_argument(
        "--gap-report", action="store_true", help="Also produce gap report (requires --verify)"
    )

    gap_p = sub.add_parser("gap-report", help="Generate gap report for a v0 file")
    gap_p.add_argument("input", type=Path, help="Input .v0 file")
    gap_p.add_argument("--workspace", type=Path, help="Lake workspace directory")
    gap_p.add_argument("--domain", type=Path, help="Domain manifest YAML file")
    gap_p.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="Lean verification timeout in seconds (default: 60)",
    )

    manifest_p = sub.add_parser("manifest", help="Search the domain manifest")
    manifest_sub = manifest_p.add_subparsers(dest="manifest_command")
    search_p = manifest_sub.add_parser("search", help="Search manifest entries by keyword")
    search_p.add_argument("keyword", type=str, help="Keyword to search for")
    search_p.add_argument("--domain", type=Path, help="Domain manifest YAML file")

    args = parser.parse_args(argv)

    if args.command == "parse":
        return parse_file_cmd(args.input)

    if args.command == "compile":
        output = args.output
        if output is None:
            output = args.input.with_suffix(".lean")

        ws = args.workspace
        if ws is None:
            ws = Path(__file__).parent.parent / "lean"

        # Handle cache
        cache = None
        wants_verify = args.verify or args.strict
        if wants_verify and not args.no_cache:
            cache = VerifyCache(ws)
            if args.clear_cache:
                cache.clear()

        try:
            return compile_file(
                args.input,
                output,
                workspace=args.workspace,
                verify=args.verify or args.strict,
                strict=args.strict,
                domain=args.domain,
                timeout=args.timeout,
                cache=cache,
                json_errors=args.json_errors,
                gap_report=args.gap_report,
            )
        finally:
            if cache is not None:
                cache.close()

    if args.command == "gap-report":
        return gap_report_cmd(
            args.input, workspace=args.workspace, domain=args.domain, timeout=args.timeout
        )

    if args.command == "manifest":
        if args.manifest_command == "search":
            return manifest_search_cmd(args.keyword, domain=args.domain)
        manifest_p.print_help()
        return 1

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
