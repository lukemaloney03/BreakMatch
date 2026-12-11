#!/bin/bash

IMAGE="us-west1-docker.pkg.dev/snappy-thought-510718-t8/breakmatch/breakmatch:latest"
METADATA="http://metadata.google.internal/computeMetadata/v1/instance/attributes"
DB_PASSWORD=$(curl -fsS -H "Metadata-Flavor: Google" "$METADATA/db-password")
SECRET_KEY=$(curl -fsS -H "Metadata-Flavor: Google" "$METADATA/secret-key")

export HOME=/home/breakmatch
mkdir -p "$HOME/.docker"
docker-credential-gcr configure-docker --registries=us-west1-docker.pkg.dev
docker pull "$IMAGE"
docker rm -f breakmatch 2>/dev/null || true
docker run -d \
    --name breakmatch \
    --restart always \
    -p 80:80 \
    -e DEBUG=False \
    -e ALLOWED_HOSTS='*' \
    -e CSRF_TRUSTED_ORIGINS='https://breakmatch.surf https://www.breakmatch.surf' \
    -e DB_NAME=breakmatch \
    -e DB_USER=breakmatch \
    -e DB_PASSWORD="$DB_PASSWORD" \
    -e DB_HOST=172.16.0.3 \
    -e DB_PORT=5432 \
    -e SECRET_KEY="$SECRET_KEY" \
    "$IMAGE"
