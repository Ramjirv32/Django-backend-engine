#!/usr/bin/env bash
# exit on error
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
# Skip migrations for MongoDB (djongo doesn't need them for our use case)
echo "Build completed successfully!"
