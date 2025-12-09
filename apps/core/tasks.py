from celery import shared_task
import time
from datetime import datetime

@shared_task
def add_numbers(x, y):
    """Simple test task that adds two numbers."""
    time.sleep(2)  # Simulate some work
    result = x + y
    print(f"Task completed: {x} + {y} = {result}")
    return result

@shared_task
def test_redis_connection():
    """Test task to verify Redis connection."""
    from django.conf import settings
    return f"Connected to Redis at: {settings.CELERY_BROKER_URL}"

@shared_task
def log_heartbeat():
    return "Heartbeat logged at", datetime.now()
