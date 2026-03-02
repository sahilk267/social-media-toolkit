from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import time
import uuid
import logging
from app.core.monitoring import track_api_request
from app.core.logging import logger

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for structured request logging and monitoring"""
    
    async def dispatch(self, request: Request, call_next):
        # Generate request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # Start timing
        start_time = time.time()
        
        # Extract request info
        method = request.method
        url = request.url.path
        client_ip = request.client.host if request.client else "unknown"
        
        # Log request start
        logger.info(
            "request_started",
            request_id=request_id,
            method=method,
            url=url,
            client_ip=client_ip,
            user_agent=request.headers.get("user-agent", ""),
            tenant_id=getattr(request.state, 'tenant_id', None)
        )
        
        # Process request
        try:
            response = await call_next(request)
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Track metrics
            track_api_request(method, url, response.status_code, duration)
            
            # Log request completion
            logger.info(
                "request_completed",
                request_id=request_id,
                method=method,
                url=url,
                status_code=response.status_code,
                duration=duration,
                tenant_id=getattr(request.state, 'tenant_id', None)
            )
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            
            return response
            
        except Exception as e:
            # Calculate duration
            duration = time.time() - start_time
            
            # Log request error
            logger.error(
                "request_error",
                request_id=request_id,
                method=method,
                url=url,
                error=str(e),
                duration=duration,
                tenant_id=getattr(request.state, 'tenant_id', None),
                exc_info=True
            )
            
            # Track error metrics
            track_api_request(method, url, 500, duration)
            
            raise
