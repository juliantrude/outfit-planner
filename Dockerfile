# syntax=docker/dockerfile:1
FROM python:3.12-slim

# uv from the official image, pinned to the version used for uv.lock.
COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    GARDEROBE_DIR=/garderobe \
    DATA_DIR=/data

WORKDIR /app

# Dependencies first (cached layer), without the project itself and without dev deps.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project

# Then the project.
COPY src ./src
RUN uv sync --locked --no-dev

# Unprivileged user. /data is the state volume; /garderobe is mounted read-only.
RUN groupadd --system app \
    && useradd --system --gid app --home-dir /app --shell /usr/sbin/nologin app \
    && mkdir -p /data /garderobe \
    && chown app:app /data
USER app

VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"

CMD ["uvicorn", "outfit_planner.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
