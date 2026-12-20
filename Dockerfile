# syntax=docker/dockerfile:1

# Build wheels separately: build tools and source stay out of the runtime image.
FROM python:3.12-slim AS builder
WORKDIR /build
COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/
RUN python -m pip wheel --no-cache-dir --wheel-dir /wheels .

# A fresh base contains only Python, installed runtime wheels and the CLI adapter.
FROM python:3.12-slim AS runtime
LABEL org.opencontainers.image.source="https://github.com/piotr-grzechnik-dev/chart-forge" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.title="Chart Forge"

# Agg renders without a display. Cache paths remain writable with a host UID override.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MPLBACKEND=Agg \
    MPLCONFIGDIR=/tmp/matplotlib \
    XDG_CACHE_HOME=/tmp/cache \
    HOME=/tmp

# BuildKit mounts wheels for this step only; no wheel/cache layer is retained.
RUN --network=none --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    python -m pip install --no-cache-dir --no-index --find-links=/wheels chartforge \
    && python -m pip check
RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app \
    && mkdir -p /app /out \
    && chown app:app /out
WORKDIR /app
COPY docker/entrypoint.py /app/container_entrypoint.py

# No privileged process is needed to read CSV and write an image.
USER 10001:10001
ENTRYPOINT ["python", "/app/container_entrypoint.py"]
CMD ["--help"]
