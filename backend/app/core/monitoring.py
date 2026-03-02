from prometheus_client import Counter, Histogram, Gauge, generate_latest, CollectorRegistry
from prometheus_client import CONTENT_TYPE_LATEST
from fastapi import Response
import time
import logging

logger = logging.getLogger(__name__)

# Create custom registry
registry = CollectorRegistry()

# Define metrics
post_published_counter = Counter(
    'posts_published_total',
    'Total posts published',
    ['platform', 'tenant_id', 'status'],
    registry=registry
)

api_request_duration = Histogram(
    'api_request_duration_seconds',
    'API request duration',
    ['method', 'endpoint', 'status_code'],
    registry=registry
)

celery_queue_length = Gauge(
    'celery_queue_length',
    'Current length of Celery queues',
    ['queue_name'],
    registry=registry
)

video_processing_duration = Histogram(
    'video_processing_duration_seconds',
    'Video processing duration',
    ['video_format', 'resolution'],
    registry=registry
)

database_connections_active = Gauge(
    'sqlalchemy_pool_connections_active',
    'Active database connections',
    registry=registry
)

database_connections_idle = Gauge(
    'sqlalchemy_pool_connections_idle',
    'Idle database connections',
    registry=registry
)

user_registrations_total = Counter(
    'user_registrations_total',
    'Total user registrations',
    ['tenant_id'],
    registry=registry
)

email_sent_total = Counter(
    'emails_sent_total',
    'Total emails sent',
    ['email_type', 'status'],
    registry=registry
)

ai_generation_total = Counter(
    'ai_generations_total',
    'Total AI content generations',
    ['provider', 'content_type', 'tenant_id'],
    registry=registry
)

storage_usage_bytes = Gauge(
    'storage_usage_bytes',
    'Storage usage in bytes',
    ['tenant_id', 'storage_type'],
    registry=registry
)

def get_metrics():
    """Get Prometheus metrics"""
    return generate_latest(registry)

def track_api_request(method: str, endpoint: str, status_code: int, duration: float):
    """Track API request metrics"""
    api_request_duration.labels(
        method=method,
        endpoint=endpoint,
        status_code=str(status_code)
    ).observe(duration)

def track_post_published(platform: str, tenant_id: str, status: str):
    """Track post publishing metrics"""
    post_published_counter.labels(
        platform=platform,
        tenant_id=tenant_id,
        status=status
    ).inc()

def track_user_registration(tenant_id: str):
    """Track user registration metrics"""
    user_registrations_total.labels(tenant_id=tenant_id).inc()

def track_email_sent(email_type: str, status: str):
    """Track email sending metrics"""
    email_sent_total.labels(email_type=email_type, status=status).inc()

def track_ai_generation(provider: str, content_type: str, tenant_id: str):
    """Track AI generation metrics"""
    ai_generation_total.labels(
        provider=provider,
        content_type=content_type,
        tenant_id=tenant_id
    ).inc()

def track_storage_usage(tenant_id: str, storage_type: str, usage_bytes: int):
    """Track storage usage metrics"""
    storage_usage_bytes.labels(
        tenant_id=tenant_id,
        storage_type=storage_type
    ).set(usage_bytes)

def track_celery_queue_length(queue_name: str, length: int):
    """Track Celery queue length"""
    celery_queue_length.labels(queue_name=queue_name).set(length)

def track_video_processing(video_format: str, resolution: str, duration: float):
    """Track video processing metrics"""
    video_processing_duration.labels(
        video_format=video_format,
        resolution=resolution
    ).observe(duration)

def track_database_connections(active: int, idle: int):
    """Track database connection metrics"""
    database_connections_active.set(active)
    database_connections_idle.set(idle)
