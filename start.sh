#!/usr/bin/env bash
set -o errexit

python manage.py migrate
gunicorn myproject.wsgi:application --workers 3 --bind 0.0.0.0:$PORT
