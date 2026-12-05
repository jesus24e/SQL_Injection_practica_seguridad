FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --requirement requirements.txt \
    && groupadd --system appgroup \
    && useradd --system --gid appgroup --home-dir /nonexistent --shell /usr/sbin/nologin appuser

COPY --chown=appuser:appgroup app.py security.py migrate_passwords.py start.sh ./
COPY --chown=appuser:appgroup templates ./templates
COPY --chown=appuser:appgroup static ./static

USER appuser:appgroup
EXPOSE 5000

CMD ["/app/start.sh"]
