# syntax=docker/dockerfile:1
ARG PYTHON_VERSION=3.14
ARG UV_VERSION=0.9.7

FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv

FROM python:${PYTHON_VERSION}-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    PATH=/opt/venv/bin:$PATH
WORKDIR /app
COPY --from=uv /uv /uvx /bin/
COPY pyproject.toml uv.lock ./

FROM base AS development
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-install-project
COPY LICENSE manage.py ./
COPY synthos ./synthos
ENV DJANGO_SETTINGS_MODULE=synthos.settings.development
CMD ["uvicorn", "synthos.asgi:application", "--host", "0.0.0.0", "--port", "8000", "--reload"]

FROM base AS build
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project
COPY LICENSE manage.py ./
COPY --exclude=**/conftest.py --exclude=**/test_*.py synthos ./synthos
# collectstatic validates the settings but never connects to PostgreSQL.
RUN DJANGO_SETTINGS_MODULE=synthos.settings.production \
    DJANGO_SECRET_KEY=build-only DJANGO_ALLOWED_HOSTS=localhost \
    DATABASE_URL=postgresql://localhost/synthos_build \
    python manage.py collectstatic --noinput

FROM python:${PYTHON_VERSION}-slim AS runtime-base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=synthos.settings.production \
    PATH=/opt/venv/bin:$PATH
WORKDIR /app
RUN groupadd --system app && useradd --system --gid app --no-create-home app \
    && install -d -o app -g app /app/data/media
COPY --from=build /opt/venv /opt/venv
COPY --from=build /app/synthos ./synthos
COPY --from=build /app/LICENSE /app/manage.py ./
COPY --from=build /app/.artifacts/staticfiles ./.artifacts/staticfiles
USER app
EXPOSE 8000
CMD ["uvicorn", "synthos.asgi:application", "--host", "0.0.0.0", "--port", "8000"]

FROM runtime-base AS release
COPY --from=release-info /version.txt /changelog.md /versions.tsv ./.artifacts/release/

FROM runtime-base AS runtime
