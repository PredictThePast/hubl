#!/bin/sh
set -e

flask --app app db upgrade
flask --app app seed
flask --app app setup-token

exec gunicorn -b 0.0.0.0:5000 --access-logfile - --error-logfile - app:app