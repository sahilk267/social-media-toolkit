from sqlalchemy import text
from sqlalchemy.orm import Session
from contextlib import contextmanager
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class TenantContext:
    """Manages tenant context for Row-Level Security (RLS)"""
    
    @staticmethod
    def set_tenant(session: Session, tenant_id: str, is_superadmin: bool = False):
        """
        Set tenant context for current session
        
        Args:
            session: SQLAlchemy session
            tenant_id: Tenant identifier
            is_superadmin: Whether user is superadmin (bypasses RLS)
        """
        try:
            session.execute(
                text("SET LOCAL app.current_tenant = :tenant_id"),
                {"tenant_id": str(tenant_id)}
            )
            session.execute(
                text("SET LOCAL app.is_superadmin = :is_superadmin"),
                {"is_superadmin": str(is_superadmin).lower()}
            )
            session.commit()
            
            logger.debug(f"Tenant context set: {tenant_id}, superadmin: {is_superadmin}")
        except Exception as e:
            logger.error(f"Failed to set tenant context: {e}")
            session.rollback()
            raise
    
    @staticmethod
    def clear_tenant(session: Session):
        """Clear tenant context (important for connection pool reuse)"""
        try:
            session.execute(text("RESET app.current_tenant"))
            session.execute(text("RESET app.is_superadmin"))
            session.commit()
            
            logger.debug("Tenant context cleared")
        except Exception as e:
            logger.warning(f"Failed to clear tenant context: {e}")
    
    @staticmethod
    def get_current_tenant(session: Session) -> Optional[str]:
        """Get current tenant from session"""
        try:
            result = session.execute(text("SELECT current_setting('app.current_tenant', true)"))
            tenant_id = result.scalar()
            return tenant_id if tenant_id != "" else None
        except Exception as e:
            logger.warning(f"Failed to get current tenant: {e}")
            return None
    
    @staticmethod
    def is_superadmin(session: Session) -> bool:
        """Check if current session is superadmin"""
        try:
            result = session.execute(text("SELECT current_setting('app.is_superadmin', true)"))
            is_superadmin = result.scalar()
            return is_superadmin == "true"
        except Exception as e:
            logger.warning(f"Failed to check superadmin status: {e}")
            return False

@contextmanager
def tenant_context(session: Session, tenant_id: str, is_superadmin: bool = False):
    """Context manager for tenant context"""
    TenantContext.set_tenant(session, tenant_id, is_superadmin)
    try:
        yield
    finally:
        TenantContext.clear_tenant(session)

class TenantIsolationError(Exception):
    """Raised when tenant isolation is violated"""
    pass

def validate_tenant_access(session: Session, tenant_id: str) -> bool:
    """
    Validate that current session has access to tenant data
    
    Args:
        session: SQLAlchemy session
        tenant_id: Tenant ID to validate access for
        
    Returns:
        True if access is allowed
        
    Raises:
        TenantIsolationError: If access is denied
    """
    current_tenant = TenantContext.get_current_tenant(session)
    is_superadmin = TenantContext.is_superadmin(session)
    
    if is_superadmin:
        return True
    
    if current_tenant != tenant_id:
        logger.warning(
            f"Tenant isolation violation: current={current_tenant}, requested={tenant_id}"
        )
        raise TenantIsolationError(f"Access denied to tenant {tenant_id}")
    
    return True
