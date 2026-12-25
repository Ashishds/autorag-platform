FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /bin/
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never

WORKDIR /app
COPY pyproject.toml uv.lock ./
# --frozen: install exactly what uv.lock pins.
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.12-slim

# AUTORAG_SKIP_DOTENV: containers are configured only through environment variables.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    PATH="/app/.venv/bin:$PATH" \
    AUTORAG_SKIP_DOTENV=1

RUN useradd --uid 1001 --create-home autorag \
    && install -d -o autorag -g autorag /app /app/storage

WORKDIR /app
COPY --from=builder /app/.venv ./.venv
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

USER autorag
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]