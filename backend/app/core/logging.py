import structlog
import logging
from pythonjsonlogger import jsonlogger
from app.core.config import settings

def setup_logging():
    """Configure structured JSON logging"""
    
    # Configure standard logging
    logHandler = logging.StreamHandler()
    formatter = jsonlogger.JsonFormatter(
        '%(timestamp)s %(level)s %(name)s %(message)s %(tenant_id)s %(user_id)s %(request_id)s'
    )
    logHandler.setFormatter(formatter)
    logging.root.addHandler(logHandler)
    logging.root.setLevel(logging.INFO)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

# Initialize logging
setup_logging()

# Get logger instance
logger = structlog.get_logger()

# Usage examples:
# logger.info("post_published", post_id=post_id, tenant_id=tenant_id, platform="instagram")
# logger.error("api_error", endpoint="/api/posts", error=str(e), tenant_id=tenant_id)
# logger.warning("rate_limit_hit", platform="instagram", retry_in="60m", tenant_id=tenant_id)
