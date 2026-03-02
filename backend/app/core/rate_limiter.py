from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, HTTPException
from jose import jwt
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Tier-based rate limits
RATE_LIMITS = {
    "free": {
        "api_calls": "100/hour",
        "posts": "10/day",
        "ai_generations": "50/day",
        "video_processing": "5/day",
        "api_requests": "1000/day"
    },
    "starter": {
        "api_calls": "1000/hour",
        "posts": "100/day",
        "ai_generations": "500/day",
        "video_processing": "50/day",
        "api_requests": "10000/day"
    },
    "professional": {
        "api_calls": "10000/hour",
        "posts": "500/day",
        "ai_generations": "2000/day",
        "video_processing": "200/day",
        "api_requests": "100000/day"
    },
    "agency": {
        "api_calls": "unlimited",
        "posts": "unlimited",
        "ai_generations": "5000/day",
        "video_processing": "500/day",
        "api_requests": "unlimited"
    }
}

def get_tenant_identifier(request: Request):
    """Extract tenant ID from JWT for tenant-aware rate limiting"""
    try:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header:
            return get_remote_address(request)  # Fallback to IP
        
        token = auth_header.replace("Bearer ", "")
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        tenant_id = payload.get("tenant_id")
        
        return f"tenant:{tenant_id}" if tenant_id else get_remote_address(request)
    except:
        return get_remote_address(request)

def get_tenant_tier(request: Request) -> str:
    """Get tenant's subscription tier for dynamic rate limiting"""
    try:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header:
            return "free"
        
        token = auth_header.replace("Bearer ", "")
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        return payload.get("subscription_tier", "free")
    except:
        return "free"

# Initialize limiter
limiter = Limiter(
    key_func=get_tenant_identifier,
    default_limits=["1000/hour"],
    storage_uri=settings.rate_limit_storage_url,
    strategy="fixed-window",
    headers_enabled=True
)

# Custom rate limit exceeded handler
def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    """Custom handler for rate limit exceeded"""
    logger.warning(
        "rate_limit_exceeded",
        tenant_id=getattr(request.state, 'tenant_id', 'unknown'),
        endpoint=request.url.path,
        limit=exc.detail
    )
    
    return HTTPException(
        status_code=429,
        detail={
            "error": "Rate limit exceeded",
            "message": exc.detail,
            "retry_after": exc.retry_after
        }
    )

# Dynamic rate limit decorator
def dynamic_rate_limit(resource_type: str):
    """Apply rate limit based on tenant tier and resource type"""
    def decorator(func):
        async def wrapper(request: Request, *args, **kwargs):
            tier = get_tenant_tier(request)
            limit = RATE_LIMITS[tier][resource_type]
            
            if limit == "unlimited":
                return await func(request, *args, **kwargs)
            
            # Check rate limit
            identifier = get_tenant_identifier(request)
            key = f"rate_limit:{resource_type}:{identifier}"
            
            # Use Redis to track usage
            import redis
            redis_client = redis.from_url(settings.rate_limit_storage_url)
            
            current = redis_client.get(key)
            if current and int(current) >= int(limit.split('/')[0]):
                raise HTTPException(
                    status_code=429,
                    detail=f"Rate limit exceeded for {resource_type}. Limit: {limit}"
                )
            
            # Increment counter
            redis_client.incr(key)
            if not redis_client.ttl(key):
                ttl = 3600 if 'hour' in limit else 86400  # 1 hour or 1 day
                redis_client.expire(key, ttl)
            
            return await func(request, *args, **kwargs)
        
        return wrapper
    return decorator

# Usage examples:
# @app.post("/api/v1/posts")
# @limiter.limit("100/hour")  # Global limit
# @dynamic_rate_limit("posts")  # Tier-based limit
# async def create_post(request: Request, post_data: PostCreate):
#     pass
