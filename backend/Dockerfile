FROM python:3.12-alpine@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc

# Minimum patched releases for the pinned Alpine 3.25 base.
RUN apk add --no-cache --upgrade 'busybox>=1.38.0-r12' 'sqlite-libs>=3.54.1-r1'

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /srv/safar
COPY requirements.lock ./
RUN python -m pip install --disable-pip-version-check --no-cache-dir \
        --require-hashes --only-binary=:all: -r requirements.lock \
    && python -m pip check
COPY app/ app/
COPY alembic/ alembic/
COPY alembic.ini ./

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health', timeout=3).close()"]
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--no-proxy-headers"]
