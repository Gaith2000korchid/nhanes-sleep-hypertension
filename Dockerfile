# linux/amd64 analysis runtime, immutable base image digests.
FROM ghcr.io/astral-sh/uv@sha256:78a7ff97cd27b7124a5f3c2aefe146170793c56a1e03321dd31a289f6d82a04f AS uv
FROM rocker/r-ver@sha256:fd4ccdd3a4a6f7ef805e2daeee2a0fe3bf126bc231f36351223baecf5a595a4c
COPY --from=uv /uv /uvx /usr/local/bin/
ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_PREFERENCE=only-managed UV_LINK_MODE=copy UV_CACHE_DIR=/tmp/uv-cache \
    R_LIBS=/opt/r-library R_LIBS_USER=/opt/r-library R_LIBS_SITE=/opt/r-library \
    MAKEFLAGS=-j2 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 TZ=UTC PYTHONDONTWRITEBYTECODE=1
WORKDIR /opt/project
COPY pyproject.toml uv.lock ./
RUN uv python install 3.12.12 && \
    uv sync --locked --no-dev --no-install-project --python 3.12.12 && \
    rm -rf /tmp/uv-cache
ENV PATH="/opt/venv/bin:${PATH}"
COPY packaging/r-lock.json packaging/install_r.py /opt/packaging/
RUN mkdir -p /opt/r-library && python /opt/packaging/install_r.py /opt/packaging/r-lock.json --install-only
RUN python /opt/packaging/install_r.py /opt/packaging/r-lock.json --verify-only && \
    python -c "import sys, pandas; assert sys.version_info[:3] == (3,12,12); print(pandas.__version__)"
COPY packaging/ubuntu_security_update.sh /opt/packaging/
RUN sh /opt/packaging/ubuntu_security_update.sh && \
    python /opt/packaging/install_r.py /opt/packaging/r-lock.json --verify-only
WORKDIR /workspace
CMD ["python", "--version"]
