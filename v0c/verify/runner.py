"""Lean verifier runner — invokes `lake env lean` and parses JSON output.

Pure process runner. Takes a .lean file path, returns structured results.
Does not know about v0 syntax, AST, or source maps.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class LeanMessage:
    """A single Lean diagnostic message."""

    severity: str  # "error", "warning", "information"
    pos_line: int  # 1-indexed
    pos_col: int  # 0-indexed
    end_line: int
    end_col: int
    message: str
    kind: str = ""  # e.g. "hasSorry"


@dataclass
class VerifyResult:
    """Result of running Lean verification on a file."""

    success: bool
    messages: list[LeanMessage]
    exit_code: int
    raw_output: str = ""

    def __post_init__(self) -> None:
        self._sorry_count = sum(1 for m in self.messages if m.kind == "hasSorry")
        self._error_count = sum(1 for m in self.messages if m.severity == "error")
        self._warning_count = sum(
            1 for m in self.messages if m.severity == "warning" and m.kind != "hasSorry"
        )

    @property
    def sorry_count(self) -> int:
        return self._sorry_count

    @property
    def error_count(self) -> int:
        return self._error_count

    @property
    def warning_count(self) -> int:
        return self._warning_count


def verify_lean_file(
    lean_file: Path,
    *,
    workspace: Path,
    timeout: float = 60.0,
) -> VerifyResult:
    """Run Lean verification on a file using `lake env lean --json`.

    Args:
        lean_file: Path to the .lean file to verify.
        workspace: Path to the Lake workspace (directory with lakefile.lean).
        timeout: Maximum seconds to wait for Lean.

    Returns:
        VerifyResult with structured messages.
    """
    cmd = ["lake", "env", "lean", "--json", str(lean_file.resolve())]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(workspace),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return VerifyResult(
            success=False,
            messages=[
                LeanMessage(
                    severity="error",
                    pos_line=0,
                    pos_col=0,
                    end_line=0,
                    end_col=0,
                    message=f"Lean verification timed out after {timeout}s",
                )
            ],
            exit_code=-1,
            raw_output="",
        )

    raw = proc.stdout + proc.stderr
    messages = _parse_json_output(raw)
    success = proc.returncode == 0

    return VerifyResult(
        success=success,
        messages=messages,
        exit_code=proc.returncode,
        raw_output=raw,
    )


_VALID_SEVERITIES = {"error", "warning", "information"}


def _parse_json_output(raw: str) -> list[LeanMessage]:
    """Parse Lean's JSON diagnostic output (one JSON object per line).

    Hardened against malformed shapes: severity must be a known string,
    pos/endPos must be dicts or are treated as absent.
    """
    messages: list[LeanMessage] = []
    for line in raw.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue

        severity = obj.get("severity")
        if not isinstance(severity, str) or severity not in _VALID_SEVERITIES:
            continue

        pos = obj.get("pos")
        pos = pos if isinstance(pos, dict) else {}
        end_pos = obj.get("endPos")
        end_pos = end_pos if isinstance(end_pos, dict) else {}

        messages.append(
            LeanMessage(
                severity=severity,
                pos_line=pos.get("line", 0) if isinstance(pos.get("line"), int) else 0,
                pos_col=pos.get("column", 0) if isinstance(pos.get("column"), int) else 0,
                end_line=end_pos.get("line", 0) if isinstance(end_pos.get("line"), int) else 0,
                end_col=end_pos.get("column", 0) if isinstance(end_pos.get("column"), int) else 0,
                message=obj.get("data", ""),
                kind=obj.get("kind", ""),
            )
        )
    return messages


# ---------------------------------------------------------------------------
# Verification cache — skip `lake env lean` when source+toolchain unchanged
# ---------------------------------------------------------------------------

_CACHE_DIR_NAME = ".v0c_cache"
_CACHE_DB_NAME = "verify.db"


def _cache_key(
    lean_source: str,
    workspace: Path,
    *,
    toolchain_bytes: bytes | None = None,
    lakefile_bytes: bytes | None = None,
) -> str:
    """SHA-256 of lean source + toolchain version + lakefile content."""
    h = hashlib.sha256()
    h.update(lean_source.encode())
    if toolchain_bytes is not None:
        h.update(toolchain_bytes)
    else:
        toolchain = workspace / "lean-toolchain"
        if toolchain.exists():
            h.update(toolchain.read_bytes())
    if lakefile_bytes is not None:
        h.update(lakefile_bytes)
    else:
        lakefile = workspace / "lakefile.lean"
        if lakefile.exists():
            h.update(lakefile.read_bytes())
    return h.hexdigest()


def _result_to_json(result: VerifyResult) -> str:
    """Serialize a VerifyResult to JSON for cache storage."""
    d = asdict(result)
    return json.dumps(d)


def _result_from_json(data: str) -> VerifyResult:
    """Deserialize a VerifyResult from cached JSON."""
    d = json.loads(data)
    messages = [LeanMessage(**m) for m in d["messages"]]
    return VerifyResult(
        success=d["success"],
        messages=messages,
        exit_code=d["exit_code"],
        raw_output=d.get("raw_output", ""),
    )


class VerifyCache:
    """SQLite-backed cache for Lean verification results.

    Stored at ``{workspace}/.v0c_cache/verify.db``. Workspace-local because
    the cache depends on the workspace's toolchain and lakefile.
    """

    def __init__(self, workspace: Path, *, max_entries: int = 500) -> None:
        self.workspace = workspace
        self._max_entries = max_entries
        self._db_dir = workspace / _CACHE_DIR_NAME
        self._db_path = self._db_dir / _CACHE_DB_NAME
        self._conn: sqlite3.Connection | None = None
        # Memoized workspace file bytes (S71): avoid re-reading on every key
        self._toolchain_bytes: bytes | None = None
        self._lakefile_bytes: bytes | None = None
        self._workspace_files_loaded = False

    def _ensure_db(self) -> sqlite3.Connection:
        if self._conn is not None:
            return self._conn
        self._db_dir.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self._db_path))
        conn.execute(
            "CREATE TABLE IF NOT EXISTS cache "
            "(key TEXT PRIMARY KEY, result_json TEXT, created TEXT)"
        )
        conn.commit()
        self._conn = conn
        return conn

    def get(self, key: str) -> VerifyResult | None:
        """Look up a cached result by key. Returns None on miss."""
        conn = self._ensure_db()
        row = conn.execute("SELECT result_json FROM cache WHERE key = ?", (key,)).fetchone()
        if row is None:
            return None
        return _result_from_json(row[0])

    def put(self, key: str, result: VerifyResult) -> None:
        """Store a verification result, evicting oldest entries if over limit."""
        conn = self._ensure_db()
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "INSERT OR REPLACE INTO cache (key, result_json, created) VALUES (?, ?, ?)",
            (key, _result_to_json(result), now),
        )
        # Evict oldest entries beyond max_entries (S46)
        count = conn.execute("SELECT COUNT(*) FROM cache").fetchone()[0]
        if count > self._max_entries:
            conn.execute(
                "DELETE FROM cache WHERE key IN "
                "(SELECT key FROM cache ORDER BY created ASC LIMIT ?)",
                (count - self._max_entries,),
            )
        conn.commit()

    def clear(self) -> None:
        """Delete all cached entries."""
        conn = self._ensure_db()
        conn.execute("DELETE FROM cache")
        conn.commit()

    def _load_workspace_files(self) -> None:
        """Load and memoize toolchain/lakefile bytes (S71)."""
        if self._workspace_files_loaded:
            return
        toolchain = self.workspace / "lean-toolchain"
        if toolchain.exists():
            self._toolchain_bytes = toolchain.read_bytes()
        lakefile = self.workspace / "lakefile.lean"
        if lakefile.exists():
            self._lakefile_bytes = lakefile.read_bytes()
        self._workspace_files_loaded = True

    def refresh(self) -> None:
        """Re-read workspace files (toolchain, lakefile) from disk.

        Call this if the workspace files may have changed since the cache
        was created (e.g. during a long-running session).
        """
        self._workspace_files_loaded = False

    def compute_key(self, lean_source: str) -> str:
        """Compute cache key with memoized workspace file bytes."""
        self._load_workspace_files()
        return _cache_key(
            lean_source,
            self.workspace,
            toolchain_bytes=self._toolchain_bytes,
            lakefile_bytes=self._lakefile_bytes,
        )

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> VerifyCache:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def cached_verify_lean_file(
    lean_file: Path,
    *,
    workspace: Path,
    timeout: float = 60.0,
    cache: VerifyCache,
) -> VerifyResult:
    """Verify a Lean file, returning a cached result when available.

    Cache key is sha256(lean_source + toolchain + lakefile). On miss,
    delegates to ``verify_lean_file`` and stores the result.
    """
    lean_source = lean_file.read_text(encoding="utf-8")
    key = cache.compute_key(lean_source)

    hit = cache.get(key)
    if hit is not None:
        return hit

    result = verify_lean_file(lean_file, workspace=workspace, timeout=timeout)
    cache.put(key, result)
    return result
