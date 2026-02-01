#!/bin/bash

# Wait for PostgreSQL to be ready
echo "Waiting for PostgreSQL..."
until pg_isready -h $DB_HOST -p $DB_PORT -U $DB_USER
do
  echo "PostgreSQL is unavailable - sleeping"
  sleep 1
done
echo "PostgreSQL started"

# Only run migrations if this is the web container
if [ "$RUN_MIGRATIONS" = "true" ]; then
  echo "Creating migrations for custom apps..."
  python manage.py makemigrations customers loans core --noinput
  
  echo "Running migrations..."
  python manage.py migrate --noinput
  
  echo "Collecting static files..."
  python manage.py collectstatic --noinput --clear
fi

# Execute the main command
exec "$@"
