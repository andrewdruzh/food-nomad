#!/bin/sh

docker compose -f docker-compose.dev.yml exec web python manage.py createsuperuser \
        --noinput \
        --first_name "Admin" \
        --last_name "User" \
        --email admin@food-nomad.com \
        --password "changeme"
