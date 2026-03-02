from celery import Celery
from kombu import Queue, Exchange
from app.core.config import settings

# Create Celery app
celery_app = Celery("marketing_platform")

# Configure Celery
celery_app.conf.update(
    broker_url=settings.redis_url,
    result_backend=settings.redis_url,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    result_expires=3600,  # 1 hour
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# Queue configuration with priorities
celery_app.conf.task_queues = (
    Queue('critical', Exchange('critical'), routing_key='critical',
          queue_arguments={'x-max-priority': 10}),
    Queue('post_publishing', Exchange('posts'), routing_key='posts.publish',
          queue_arguments={'x-max-priority': 8}),
    Queue('video_processing', Exchange('media'), routing_key='media.video',
          queue_arguments={'x-max-priority': 5}),
    Queue('analytics_fetch', Exchange('analytics'), routing_key='analytics.fetch',
          queue_arguments={'x-max-priority': 3}),
    Queue('email_sending', Exchange('email'), routing_key='email.send',
          queue_arguments={'x-max-priority': 7}),
    Queue('ai_generation', Exchange('ai'), routing_key='ai.generate',
          queue_arguments={'x-max-priority': 6}),
    Queue('default', Exchange('default'), routing_key='default'),
)

# Task routing
celery_app.conf.task_routes = {
    'app.workers.tasks.post_tasks.publish_to_*': {'queue': 'post_publishing'},
    'app.workers.tasks.video_tasks.process_video': {'queue': 'video_processing'},
    'app.workers.tasks.analytics_tasks.fetch_analytics': {'queue': 'analytics_fetch'},
    'app.workers.tasks.email_tasks.send_email': {'queue': 'email_sending'},
    'app.workers.tasks.ai_tasks.generate_content': {'queue': 'ai_generation'},
}

# Task execution limits
celery_app.conf.task_time_limit = 300  # 5 minutes hard limit
celery_app.conf.task_soft_time_limit = 240  # 4 minutes soft limit

# Rate limiting
celery_app.conf.task_annotations = {
    'app.workers.tasks.post_tasks.publish_to_instagram': {
        'rate_limit': '25/h',  # Instagram: max 25 posts/hour
    },
    'app.workers.tasks.ai_tasks.generate_with_gemini': {
        'rate_limit': '1500/d',  # Gemini free tier: 1500/day
    },
}

# Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    'cleanup-temp-files': {
        'task': 'app.workers.tasks.cleanup_tasks.cleanup_temp_files',
        'schedule': 21600.0,  # Every 6 hours
    },
    'fetch-analytics': {
        'task': 'app.workers.tasks.analytics_tasks.fetch_all_analytics',
        'schedule': 3600.0,  # Every hour
    },
    'send-scheduled-posts': {
        'task': 'app.workers.tasks.post_tasks.process_scheduled_posts',
        'schedule': 60.0,  # Every minute
    },
}

# Auto-discover tasks
celery_app.autodiscover_tasks(['app.workers.tasks'])
