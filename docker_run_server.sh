#!/bin/bash

python manage.py migrate --noinput
python manage.py loaddata surf_spots

echo "Starting Gunicorn..."
gunicorn config.wsgi:application \
    --bind 127.0.0.1:8000 \
    --workers 8 \
    --threads 4 \
    --log-level debug \
    --access-logfile - \
    --error-logfile - \
    --capture-output &

echo "Starting NGINX..."
nginx -g "daemon off;"
