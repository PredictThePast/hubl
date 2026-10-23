#!/bin/sh
set -e

flask --app app db upgrade
flask --app app seed

exec gunicorn -b 0.0.0.0:5000 app:app