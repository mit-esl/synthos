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
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-install-project
COPY manage.py ./
COPY esl ./esl
ENV DJANGO_SETTINGS_MODULE=esl.settings.development
CMD ["uvicorn", "esl.asgi:application", "--host", "0.0.0.0", "--port", "8000", "--reload"]

FROM base AS build
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project
COPY manage.py ./
COPY esl ./esl
RUN DJANGO_SETTINGS_MODULE=esl.settings.production \
    DJANGO_SECRET_KEY=build-only DJANGO_ALLOWED_HOSTS=localhost \
    DATABASE_URL=sqlite:///:memory: python manage.py collectstatic --noinput

FROM python:${PYTHON_VERSION}-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=esl.settings.production \
    PATH=/opt/venv/bin:$PATH
WORKDIR /app
RUN groupadd --system app && useradd --system --gid app --no-create-home app \
    && install -d -o app -g app /app/data/media
COPY --from=build /opt/venv /opt/venv
COPY --from=build /app/esl ./esl
COPY --from=build /app/manage.py ./
COPY --from=build /app/.artifacts/staticfiles ./.artifacts/staticfiles
USER app
EXPOSE 8000
CMD ["uvicorn", "esl.asgi:application", "--host", "0.0.0.0", "--port", "8000"]
