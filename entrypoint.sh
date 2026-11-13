#!/bin/sh
set -e

flask --app app db upgrade
flask --app app seed
flask --app app setup-token
python -m services.tls

exec gunicorn -b 0.0.0.0:5443 \
  --certfile "${TLS_CERT:-/app/data/certs/hubl.crt}" \
  --keyfile "${TLS_KEY:-/app/data/certs/hubl.key}" \
  --access-logfile - --error-logfile - app:app