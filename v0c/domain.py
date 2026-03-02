"""Domain manifest loader — reads YAML, resolves names, suggests fixes.

The manifest maps v0 domain names (e.g. RA.bounded_above) to Lean targets.
Three mapping modes: direct, abbrev, bridge.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class DomainEntry:
    """One entry in the domain manifest."""

    v0_name: str
    lean_target: str
    mapping: str  # "direct" | "abbrev" | "bridge"
    bridge_lemma: str | None
    chapter: int = 0
    abbott_ref: str = ""
    notes: str | None = None
    call_pattern: str | None = None  # e.g. "bounded_above S" showing arg positions


@dataclass
class DomainManifest:
    """Loaded domain manifest with lookup and fuzzy-match support."""

    version: int
    mathlib_tag: str
    lean_toolchain: str
    entries: list[DomainEntry]
    _index: dict[str, DomainEntry]

    def lookup(self, v0_name: str) -> DomainEntry | None:
        """Look up a v0 name in the manifest."""
        return self._index.get(v0_name)

    def fuzzy_match(self, name: str, max_distance: int = 3, top_n: int = 2) -> list[str]:
        """Return closest v0_name suggestions by Levenshtein distance."""
        scored = []
        for entry_name in self._index:
            d = _levenshtein(name, entry_name)
            if d <= max_distance:
                scored.append((d, entry_name))
        scored.sort()
        return [name for _, name in scored[:top_n]]

    @property
    def entry_count(self) -> int:
        return len(self.entries)


_manifest_cache: dict[Path, tuple[float, DomainManifest]] = {}


def load_manifest(path: Path) -> DomainManifest:
    """Load a domain manifest from a YAML file (cached by mtime)."""
    resolved = path.resolve()
    mtime = resolved.stat().st_mtime
    cached = _manifest_cache.get(resolved)
    if cached is not None and cached[0] == mtime:
        return cached[1]
    raw = yaml.safe_load(resolved.read_text(encoding="utf-8"))
    result = _parse_manifest(raw, path)
    _manifest_cache[resolved] = (mtime, result)
    return result


_VALID_MAPPINGS = {"direct", "abbrev", "bridge"}
_REQUIRED_ENTRY_FIELDS = {"v0_name", "lean_target", "mapping"}
_OPTIONAL_ENTRY_FIELDS = {"bridge_lemma", "notes", "call_pattern", "chapter", "abbott_ref"}
_ALL_ENTRY_FIELDS = _REQUIRED_ENTRY_FIELDS | _OPTIONAL_ENTRY_FIELDS


def _parse_manifest(raw: dict[str, Any], path: Path) -> DomainManifest:
    """Parse raw YAML dict into a DomainManifest with schema validation."""
    version = raw.get("version", 1)
    mathlib_tag = raw.get("mathlib_tag", "")
    lean_toolchain = raw.get("lean_toolchain", "")

    entries: list[DomainEntry] = []
    seen_names: set[str] = set()

    for i, item in enumerate(raw.get("entries", [])):
        # Required fields
        for field in _REQUIRED_ENTRY_FIELDS:
            if field not in item:
                raise ValueError(f"Entry {i} missing required field '{field}' in {path}")

        v0_name = item["v0_name"]
        if v0_name in seen_names:
            raise ValueError(f"Duplicate v0_name '{v0_name}' in {path}")
        seen_names.add(v0_name)

        # Mapping mode validation
        mapping = item["mapping"]
        if mapping not in _VALID_MAPPINGS:
            raise ValueError(
                f"Entry '{v0_name}': mapping '{mapping}' not in {_VALID_MAPPINGS} ({path})"
            )

        # Bridge lemma required for bridge mapping
        if mapping == "bridge" and not item.get("bridge_lemma"):
            raise ValueError(f"Entry '{v0_name}': bridge mapping requires bridge_lemma ({path})")

        # Unknown fields
        unknown = set(item.keys()) - _ALL_ENTRY_FIELDS
        if unknown:
            raise ValueError(f"Entry '{v0_name}': unknown fields {unknown} ({path})")

        entries.append(
            DomainEntry(
                v0_name=v0_name,
                lean_target=item["lean_target"],
                mapping=mapping,
                bridge_lemma=item.get("bridge_lemma"),
                chapter=item.get("chapter", 0),
                abbott_ref=item.get("abbott_ref", ""),
                notes=item.get("notes"),
                call_pattern=item.get("call_pattern"),
            )
        )

    index = {e.v0_name: e for e in entries}
    return DomainManifest(
        version=version,
        mathlib_tag=mathlib_tag,
        lean_toolchain=lean_toolchain,
        entries=entries,
        _index=index,
    )


def _levenshtein(a: str, b: str) -> int:
    """Compute Levenshtein edit distance between two strings."""
    if len(a) < len(b):
        return _levenshtein(b, a)
    if len(b) == 0:
        return len(a)

    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + cost))
        prev = curr
    return prev[len(b)]
