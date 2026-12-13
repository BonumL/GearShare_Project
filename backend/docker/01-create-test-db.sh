#!/bin/sh
set -e

if ! psql -tAc "SELECT 1 FROM pg_database WHERE datname = 'gearshare_test'" \
  --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" | grep -q 1; then
  createdb --username "$POSTGRES_USER" gearshare_test
fi
