# Viveka AI V2 — Reproducible single-origin production image (CP44).
# Default mode is strictly keyless offline exploration (VIVEKA_DEPLOY_MODE=offline).
# Live judge mode requires explicit opt-in, secrets, expiry, and a persistent volume.

# ---- Stage 1: Build React/Vite frontend ----
FROM node:22-alpine AS frontend-build
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: Minimal Python runtime ----
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src \
    CONFORMAINDIC_STATIC_DIR=/app/frontend/dist \
    CONFORMAINDIC_SERVE_STATIC=1 \
    CONFORMAINDIC_ADAPTER_HOST=0.0.0.0 \
    CONFORMAINDIC_ENABLE_HSTS=1 \
    PORT=8787 \
    VIVEKA_DEPLOY_MODE=offline \
    CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1

RUN groupadd --gid 10001 viveka \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin viveka \
    && mkdir -p /app /var/lib/viveka \
    && chown 10001:10001 /var/lib/viveka \
    && chmod 0700 /var/lib/viveka

WORKDIR /app

COPY requirements-prod.txt ./
RUN pip install --upgrade pip && pip install -r requirements-prod.txt

COPY --chown=10001:10001 src/ ./src/
COPY --chown=10001:10001 --from=frontend-build /build/frontend/dist ./frontend/dist
COPY --chown=10001:10001 scripts/production_entrypoint.py ./scripts/production_entrypoint.py
COPY --chown=10001:10001 THIRD_PARTY_NOTICES.md ./THIRD_PARTY_NOTICES.md

USER 10001:10001
EXPOSE 8787

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; port = os.environ.get('PORT', '8787'); urllib.request.urlopen(f'http://127.0.0.1:{port}/healthz', timeout=3).read()"

CMD ["python", "-B", "/app/scripts/production_entrypoint.py"]
