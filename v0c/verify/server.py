"""Persistent Lean 4 language server for fast repeated verification.

Keeps a ``lake serve`` process alive across multiple verifications.
After the first file loads imports, subsequent files with the same
imports reuse the cached environment via ``textDocument/didChange``.
"""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from pathlib import Path

from v0c.verify.runner import LeanMessage, VerifyResult

# LSP severity codes → our string severities
_LSP_SEVERITY = {1: "error", 2: "warning", 3: "information", 4: "hint"}


def _path_to_uri(p: Path) -> str:
    """Convert a Path to a file:// URI."""
    return f"file://{p.resolve()}"


def _lsp_diags_to_messages(diags: list[dict]) -> list[LeanMessage]:
    """Convert LSP diagnostic dicts to LeanMessage objects."""
    messages = []
    for d in diags:
        severity = _LSP_SEVERITY.get(d.get("severity", 1), "error")
        r = d.get("range", {})
        start = r.get("start", {})
        end = r.get("end", {})

        msg_text = d.get("message", "")

        # Detect sorry: check structured data first, then message text
        kind = ""
        data = d.get("data")
        if (
            isinstance(data, dict)
            and data.get("hasSorry")
            or severity == "warning"
            and "declaration uses 'sorry'" in msg_text
        ):
            kind = "hasSorry"

        messages.append(
            LeanMessage(
                severity=severity,
                pos_line=start.get("line", 0) + 1,  # LSP 0-indexed → 1-indexed
                pos_col=start.get("character", 0),
                end_line=end.get("line", 0) + 1,
                end_col=end.get("character", 0),
                message=msg_text,
                kind=kind,
            )
        )
    return messages


class LeanServer:
    """LSP client wrapping a persistent Lean 4 server process.

    Uses a single virtual file URI. The first ``verify()`` call opens the
    file (triggering import loading); subsequent calls use ``didChange``
    so Lean's incremental checker reuses cached imports.

    Usage::

        with LeanServer(workspace) as server:
            r1 = server.verify("import Mathlib.Tactic\\ntheorem t : True := trivial")
            r2 = server.verify("import Mathlib.Tactic\\ntheorem t2 : 1+1=2 := rfl")
    """

    def __init__(self, workspace: Path, *, timeout: float = 120.0) -> None:
        self.workspace = workspace
        self._timeout = timeout
        self._request_id = 0
        self._version = 0
        self._uri = _path_to_uri(workspace / "_v0c_verify.lean")
        self._opened = False

        # Shared state (protected by _lock)
        self._lock = threading.Lock()
        self._diagnostics: list[dict] = []
        self._processing = True
        self._pending: dict[int, tuple[threading.Event, dict | None]] = {}

        # Serialize verify() calls (S42: prevent concurrent state corruption)
        self._verify_lock = threading.Lock()

        # Start server
        self._proc = subprocess.Popen(
            ["lake", "serve", "--", "-Dserver.reportDelayMs=0"],
            cwd=str(workspace),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )

        # Reader thread
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

        # LSP handshake
        self._initialize()

    # --- Low-level transport ---

    def _send(self, msg: dict) -> None:
        body = json.dumps(msg).encode("utf-8")
        header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
        assert self._proc.stdin is not None
        self._proc.stdin.write(header + body)
        self._proc.stdin.flush()

    def _read_message(self) -> dict:  # type: ignore[type-arg]
        # Read headers until empty line (LSP spec: multiple headers possible)
        assert self._proc.stdout is not None
        headers: dict[str, str] = {}
        while True:
            line = self._proc.stdout.readline()
            if not line:
                raise EOFError("Server closed stdout")
            line = line.rstrip(b"\r\n")
            if not line:  # empty line = end of headers
                break
            name, _, value = line.decode("ascii").partition(":")
            headers[name.strip()] = value.strip()

        content_length = int(headers["Content-Length"])
        body = self._proc.stdout.read(content_length)
        return json.loads(body)  # type: ignore[no-any-return]

    def _read_loop(self) -> None:
        while True:
            try:
                msg = self._read_message()
            except (EOFError, ValueError, OSError):
                break

            # Match responses to pending requests
            msg_id = msg.get("id")
            if msg_id is not None:
                with self._lock:
                    if msg_id in self._pending:
                        event, _ = self._pending[msg_id]
                        self._pending[msg_id] = (event, msg.get("result", msg))
                        event.set()

            method = msg.get("method")

            if method == "textDocument/publishDiagnostics":
                with self._lock:
                    self._diagnostics = msg["params"].get("diagnostics", [])

            elif method == "$/lean/fileProgress":
                processing = msg["params"].get("processing", [])
                with self._lock:
                    self._processing = len(processing) > 0

    # --- JSON-RPC helpers ---

    def _request(self, method: str, params: dict) -> dict | None:
        rid = self._request_id
        self._request_id += 1
        event = threading.Event()
        with self._lock:
            self._pending[rid] = (event, None)
        self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        event.wait(timeout=self._timeout)
        with self._lock:
            _, result = self._pending.pop(rid, (None, None))
        return result

    def _notify(self, method: str, params: dict) -> None:
        self._send({"jsonrpc": "2.0", "method": method, "params": params})

    def _initialize(self) -> None:
        self._request(
            "initialize",
            {
                "processId": os.getpid(),
                "rootUri": _path_to_uri(self.workspace),
                "capabilities": {},
                "initializationOptions": {"editDelay": 0, "hasWidgets": False},
            },
        )
        self._notify("initialized", {})

    # --- Public API ---

    def verify(self, lean_source: str, *, timeout: float | None = None) -> VerifyResult:
        """Verify Lean source and return structured result.

        First call uses ``didOpen``; subsequent calls use ``didChange``
        on the same URI so Lean's incremental checker reuses cached imports.

        Serialized via ``_verify_lock`` — only one verification at a time.
        """
        with self._verify_lock:
            return self._verify_impl(lean_source, timeout=timeout)

    def _verify_impl(self, lean_source: str, *, timeout: float | None = None) -> VerifyResult:
        t = timeout or self._timeout

        # Reset state
        with self._lock:
            self._diagnostics = []
            self._processing = True

        if not self._opened:
            self._notify(
                "textDocument/didOpen",
                {
                    "textDocument": {
                        "uri": self._uri,
                        "languageId": "lean",
                        "version": self._version,
                        "text": lean_source,
                    },
                    "dependencyBuildMode": "once",
                },
            )
            self._opened = True
        else:
            self._version += 1
            self._notify(
                "textDocument/didChange",
                {
                    "textDocument": {"uri": self._uri, "version": self._version},
                    "contentChanges": [{"text": lean_source}],
                },
            )

        # Wait for processing to complete
        deadline = time.monotonic() + t
        while time.monotonic() < deadline:
            with self._lock:
                if not self._processing:
                    break
            time.sleep(0.05)
        else:
            return VerifyResult(
                success=False,
                messages=[
                    LeanMessage(
                        severity="error",
                        pos_line=0,
                        pos_col=0,
                        end_line=0,
                        end_col=0,
                        message=f"Lean server timed out after {t}s",
                    )
                ],
                exit_code=-1,
            )

        # Grace period for final diagnostics after processing=[]
        time.sleep(0.1)

        with self._lock:
            diags = list(self._diagnostics)

        messages = _lsp_diags_to_messages(diags)
        has_errors = any(m.severity == "error" for m in messages)

        return VerifyResult(
            success=not has_errors,
            messages=messages,
            exit_code=1 if has_errors else 0,
        )

    def close(self) -> None:
        """Shut down the server process."""
        try:
            if self._opened:
                self._notify(
                    "textDocument/didClose",
                    {"textDocument": {"uri": self._uri}},
                )
            self._request("shutdown", {})
            self._notify("exit", {})
        except (BrokenPipeError, OSError):
            pass
        try:
            self._proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._proc.kill()

    def __enter__(self) -> LeanServer:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
