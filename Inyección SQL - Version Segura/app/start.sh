#!/bin/sh
set -eu
python -c 'from app import preparar; preparar()'
exec gunicorn --bind=0.0.0.0:5000 --workers=2 --threads=4 --timeout=30 --access-logfile=- --error-logfile=- app:app
