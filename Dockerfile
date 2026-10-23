FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential pkg-config libvirt-dev \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 appuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=appuser:appuser . .

USER appuser

EXPOSE 5000

COPY entrypoint.sh ./entrypoint.sh
CMD ["sh", "./entrypoint.sh"]