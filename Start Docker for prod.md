// It uses .env.prod file, can copy contents from `env.prof.example`

docker-compose -f docker-compose.prod.yml build
docker-compose -f docker-compose.prod.yml up -d


docker-compose -f docker-compose.prod.yml exec web python manage.py migrate
docker-compose -f docker-compose.prod.yml exec web python manage.py collectstatic --noinput

Verify:
docker-compose -f docker-compose.prod.yml ps → all services Up
Browse http://localhost (Nginx → Gunicorn). Static/media should load via Nginx.
Optional: http://localhost:5555/ for Flower (use credentials from .env.prod).
