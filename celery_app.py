from celery import Celery
import os
import sys

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import config

def make_celery():
    celery = Celery(
        'groqy_mapper',
        broker=config.CELERY_BROKER_URL,
        backend=config.CELERY_RESULT_BACKEND,
        include=['tasks']
    )
    
    # Update configuration
    celery.conf.update(
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='UTC',
        enable_utc=True,
        task_track_started=True,
        # Removed complex queue routing - use default queue for all tasks
        worker_prefetch_multiplier=1,
        task_acks_late=True,
        worker_max_tasks_per_child=1000,
        # Task time limits
        task_soft_time_limit=300,  # 5 minutes
        task_time_limit=600,       # 10 minutes
        # Result backend settings
        result_expires=3600,       # 1 hour
        result_persistent=True,
        # Windows-specific fixes for permission errors
        worker_pool='solo',  # Use solo pool to avoid multiprocessing issues on Windows
        worker_concurrency=1,  # Single worker to avoid permission conflicts
    )
    
    return celery

# Create Celery instance
celery = make_celery()

if __name__ == '__main__':
    celery.start() 