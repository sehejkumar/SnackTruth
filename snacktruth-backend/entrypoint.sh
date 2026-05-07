#!/usr/bin/env bash
set -e
# optional migrations (ignore failures if none)
flask db upgrade || true
# minimal seed so endpoints don't 500
python -m app.seed_minimal || true
# start app
exec gunicorn --workers 2 --bind 0.0.0.0:5000 wsgi:app
