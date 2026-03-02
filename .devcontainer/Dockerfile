ARG BASE_IMAGE=mcr.microsoft.com/devcontainers/python:1-3.12-bookworm
FROM ${BASE_IMAGE}

# Avoid interactive prompts during package installation.
ENV DEBIAN_FRONTEND=noninteractive
ENV ELAN_HOME=/usr/local/elan
ENV PATH="${ELAN_HOME}/bin:${PATH}"

# Install system dependencies required by tooling and cache sync.
# The devcontainers base image ships a Yarn apt source with an expired GPG key.
RUN rm -f /etc/apt/sources.list.d/yarn.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
        jq \
        make \
        rsync \
    && rm -rf /var/lib/apt/lists/*

# Install elan (Lean version manager) and Lean 4.27.0.
ARG LEAN_VERSION=v4.27.0
RUN curl -sSf https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh \
    | sh -s -- -y --no-modify-path --default-toolchain leanprover/lean4:${LEAN_VERSION} \
    && chmod -R a+rx "${ELAN_HOME}"

# Build and store Lean/Mathlib cache outside /workspace so bind mounts do not hide it.
WORKDIR /tmp/lean-cache-src
COPY lean/ ./
RUN rm -rf .lake \
    && lake update \
    && lake exe cache get \
    && lake build \
    && mkdir -p /opt/lean-cache \
    && cp -a .lake /opt/lean-cache/.lake \
    && cp -a lake-manifest.json /opt/lean-cache/lake-manifest.json \
    && sha256sum lean-toolchain lakefile.lean lake-manifest.json | sha256sum | awk '{print $1}' > /opt/lean-cache/cache-version.txt

WORKDIR /workspace

# Entrypoint hydrates /workspace/lean/.lake from /opt/lean-cache when needed.
COPY .devcontainer/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]

# Copy project files for pip install.
COPY pyproject.toml ./
COPY v0c/ v0c/

# Install Python project with dev + docs dependencies.
RUN pip install --no-cache-dir -e ".[dev,docs]"

# Install Playwright + Chromium for docs rendering verification.
RUN pip install --no-cache-dir playwright \
    && python -m playwright install --with-deps chromium

# Verify installations.
RUN python --version && lean --version && jq --version && git --version \
    && sphinx-build --version && pytest --version && ruff --version \
    && python -m playwright --version
