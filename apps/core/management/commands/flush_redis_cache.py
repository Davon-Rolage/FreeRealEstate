from django.core.management.base import BaseCommand
from django.core.cache import cache
from django.conf import settings


class Command(BaseCommand):
    help = 'Flush Redis cache (Django cache and optionally all Redis keys)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--all',
            action='store_true',
            dest='flush_all',
            help='Flush all Redis keys (not just Django cache)',
        )
        parser.add_argument(
            '--db',
            type=int,
            default=None,
            help='Redis database number to flush (default: auto-detect from REDIS_URL)',
        )

    def handle(self, *args, **options):
        flush_all = options['flush_all']
        db = options['db']

        # Clear Django's cache framework
        self.stdout.write('Clearing Django cache...')
        cache.clear()
        self.stdout.write(self.style.SUCCESS('Django cache cleared.'))

        # Optionally flush all Redis keys directly
        if flush_all:
            self.stdout.write('Flushing all Redis keys...')
            try:
                import redis
                redis_url = getattr(settings, 'REDIS_URL', 'redis://redis:6379/0')
                
                # Parse Redis URL to get host, port, db
                from urllib.parse import urlparse
                parsed = urlparse(redis_url)
                
                host = parsed.hostname or 'redis'
                port = parsed.port or 6379
                redis_db = db if db is not None else (parsed.path.lstrip('/') or '0')
                try:
                    redis_db = int(redis_db)
                except ValueError:
                    redis_db = 0
                
                password = parsed.password
                
                client = redis.Redis(
                    host=host,
                    port=port,
                    db=redis_db,
                    password=password,
                    decode_responses=True,
                )
                client.flushdb()
                self.stdout.write(self.style.SUCCESS(f'Redis DB {redis_db} flushed.'))
                
                # Also flush Celery broker DB if different
                celery_url = getattr(settings, 'CELERY_BROKER_URL', None)
                if celery_url and celery_url != redis_url:
                    parsed_celery = urlparse(celery_url)
                    celery_host = parsed_celery.hostname or host
                    celery_port = parsed_celery.port or port
                    celery_db = parsed_celery.path.lstrip('/') or '0'
                    try:
                        celery_db = int(celery_db)
                    except ValueError:
                        celery_db = 0
                    
                    if celery_db != redis_db:
                        celery_client = redis.Redis(
                            host=celery_host,
                            port=celery_port,
                            db=celery_db,
                            password=parsed_celery.password or password,
                            decode_responses=True,
                        )
                        celery_client.flushdb()
                        self.stdout.write(self.style.SUCCESS(f'Celery Redis DB {celery_db} flushed.'))
                        
            except ImportError:
                self.stdout.write(self.style.WARNING(
                    'redis-py not installed. Skipping direct Redis flush. '
                    'Django cache was still cleared.'
                ))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Error flushing Redis: {e}'))

        self.stdout.write(self.style.SUCCESS('Cache flush complete.'))
