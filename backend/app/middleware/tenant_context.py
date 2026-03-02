from fastapi import Request, HTTPException, Depends
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.multi_tenant import TenantContext
from app.core.logging import logger
import logging

logger = logging.getLogger(__name__)

class TenantMiddleware:
    """Extract tenant from JWT and set RLS context"""
    
    async def __call__(self, request: Request, call_next):
        # Extract JWT token
        auth_header = request.headers.get("Authorization", "")
        token = auth_header.replace("Bearer ", "") if auth_header.startswith("Bearer ") else ""
        
        if not token:
            # Public endpoints allowed
            return await call_next(request)
        
        try:
            # Decode JWT and extract tenant_id
            payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
            tenant_id = payload.get("tenant_id")
            user_id = payload.get("user_id")
            is_superadmin = payload.get("is_superadmin", False)
            
            if not tenant_id:
                logger.warning("jwt_missing_tenant_id", token_payload=payload)
                raise HTTPException(status_code=401, detail="Invalid token: missing tenant_id")
            
            # Store in request state
            request.state.tenant_id = tenant_id
            request.state.user_id = user_id
            request.state.is_superadmin = is_superadmin
            
            # Set RLS context in database session
            db = next(get_db())
            try:
                TenantContext.set_tenant(db, tenant_id, is_superadmin)
                
                response = await call_next(request)
                
                # Clear context after request
                TenantContext.clear_tenant(db)
                
                return response
                
            finally:
                db.close()
            
        except JWTError as e:
            logger.warning("jwt_decode_error", error=str(e))
            raise HTTPException(status_code=401, detail="Invalid token")
        except Exception as e:
            logger.error("tenant_middleware_error", error=str(e), exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

# Dependency to get current tenant
async def get_current_tenant(request: Request) -> str:
    """Get current tenant from request state"""
    tenant_id = getattr(request.state, 'tenant_id', None)
    if not tenant_id:
        raise HTTPException(status_code=401, detail="Authentication required")
    return tenant_id

# Dependency to get current user
async def get_current_user(request: Request) -> str:
    """Get current user from request state"""
    user_id = getattr(request.state, 'user_id', None)
    if not user_id:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user_id

# Dependency to check if user is superadmin
async def get_is_superadmin(request: Request) -> bool:
    """Check if current user is superadmin"""
    return getattr(request.state, 'is_superadmin', False)
