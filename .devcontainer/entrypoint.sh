#!/usr/bin/env bash
set -euo pipefail

CACHE_ROOT="/opt/lean-cache"
CACHE_LAKE_DIR="${CACHE_ROOT}/.lake"
CACHE_MANIFEST="${CACHE_ROOT}/lake-manifest.json"
CACHE_VERSION_FILE="${CACHE_ROOT}/cache-version.txt"

WORKSPACE_LEAN_DIR="/workspace/lean"
TARGET_LAKE_DIR="${WORKSPACE_LEAN_DIR}/.lake"
TARGET_VERSION_FILE="${TARGET_LAKE_DIR}/.v0-cache-version"

if [ -d "${WORKSPACE_LEAN_DIR}" ] && [ -d "${CACHE_LAKE_DIR}" ]; then
  cached_version="$(cat "${CACHE_VERSION_FILE}" 2>/dev/null || true)"
  current_version="$(cat "${TARGET_VERSION_FILE}" 2>/dev/null || true)"

  if [ ! -d "${TARGET_LAKE_DIR}/packages/mathlib" ] || [ "${cached_version}" != "${current_version}" ]; then
    echo "Hydrating Lean cache into /workspace/lean/.lake ..."
    mkdir -p "${TARGET_LAKE_DIR}"
    rsync -a --delete "${CACHE_LAKE_DIR}/" "${TARGET_LAKE_DIR}/"
    cp -f "${CACHE_MANIFEST}" "${WORKSPACE_LEAN_DIR}/lake-manifest.json"
    if [ -n "${cached_version}" ]; then
      printf '%s\n' "${cached_version}" > "${TARGET_VERSION_FILE}"
    fi
    echo "Lean cache ready."
  fi
fi

exec "$@"
