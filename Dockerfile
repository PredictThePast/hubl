FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc pkg-config libvirt-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn
COPY . .

EXPOSE 5000
CMD ["gunicorn", "-b", "0.0.0.0:5050", "app:app"]