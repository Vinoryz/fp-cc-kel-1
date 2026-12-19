FROM docker.io/library/python:3.13-slim AS base
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 PIP_ROOT_USER_ACTION=ignore
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app.py gunicorn.conf.py ./
COPY templates templates

# docker build --target test ... : image untuk lint dan unit test
FROM base AS test
COPY requirements-dev.txt ruff.toml ./
RUN pip install -r requirements-dev.txt
COPY tests tests
CMD ["sh", "-c", "ruff check --no-cache . && pytest -q -p no:cacheprovider"]

# target terakhir = image yang dijalankan PaaS
FROM base AS final
ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION
RUN useradd --uid 10001 --no-create-home app
USER 10001
EXPOSE 8000
CMD ["gunicorn", "app:app"]
