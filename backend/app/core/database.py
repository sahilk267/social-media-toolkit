from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from contextlib import contextmanager
from typing import Generator
import logging

from .config import settings

logger = logging.getLogger(__name__)

# Create database engine with production-ready configuration
engine = create_engine(
    settings.database_url,
    poolclass=QueuePool,
    pool_size=settings.database_pool_size,
    max_overflow=settings.database_max_overflow,
    pool_timeout=settings.database_pool_timeout,
    pool_recycle=settings.database_pool_recycle,
    pool_pre_ping=True,
    echo=settings.debug,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Connection pool event to clear tenant context on connection return
@event.listens_for(engine, "connect")
def receive_connect(dbapi_conn, connection_record):
    """Clear tenant context when connection returned to pool"""
    try:
        cursor = dbapi_conn.cursor()
        cursor.execute("RESET app.current_tenant")
        cursor.execute("RESET app.is_superadmin")
        cursor.close()
    except Exception as e:
        logger.warning(f"Failed to clear tenant context: {e}")

def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency for database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        # Clear tenant context before returning connection to pool
        try:
            db.execute("RESET app.current_tenant")
            db.execute("RESET app.is_superadmin")
        except Exception as e:
            logger.warning(f"Failed to clear tenant context: {e}")
        db.close()

@contextmanager
def get_db_session():
    """Context manager for database session"""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        try:
            db.execute("RESET app.current_tenant")
            db.execute("RESET app.is_superadmin")
        except Exception as e:
            logger.warning(f"Failed to clear tenant context: {e}")
        db.close()
