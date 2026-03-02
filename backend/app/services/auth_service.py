"""Authentication service for user registration, login, and token management"""
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from sqlalchemy.orm import Session
from jose import JWTError, jwt

from app.core.config import settings
from app.core.security import verify_password, get_password_hash
from app.core.multi_tenant import TenantContext
from app.models.user import User
from app.models.tenant import Tenant
from app.schemas.auth import UserRegister, UserLogin
import secrets


class AuthService:
    """Authentication service"""
    
    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token"""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
        
        to_encode.update({
            "exp": expire,
            "type": "access"
        })
        
        encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
        return encoded_jwt
    
    @staticmethod
    def create_refresh_token(data: dict) -> str:
        """Create refresh token"""
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
        
        to_encode.update({
            "exp": expire,
            "type": "refresh"
        })
        
        encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
        return encoded_jwt
    
    @staticmethod
    def verify_token(token: str, token_type: str = "access") -> Optional[dict]:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
            
            if payload.get("type") != token_type:
                return None
            
            return payload
        except JWTError:
            return None
    
    @staticmethod
    def register_user(db: Session, user_data: UserRegister) -> Tuple[User, Tenant]:
        """Register a new user and optionally create a tenant"""
        # Check if user already exists
        existing_user = db.query(User).filter(User.email == user_data.email.lower()).first()
        if existing_user:
            raise ValueError("User with this email already exists")
        
        # Create tenant if tenant_name provided
        tenant = None
        if user_data.tenant_name:
            # Check if tenant name already exists
            existing_tenant = db.query(Tenant).filter(Tenant.slug == user_data.tenant_name.lower().replace(" ", "-")).first()
            if existing_tenant:
                raise ValueError("Tenant with this name already exists")
            
            tenant = Tenant(
                name=user_data.tenant_name,
                slug=user_data.tenant_name.lower().replace(" ", "-"),
                subscription_tier="free",
                subscription_status="active"
            )
            db.add(tenant)
            db.flush()  # Get tenant ID
        
        # If no tenant created, find or create default tenant
        if not tenant:
            # For now, create a personal tenant for the user
            tenant = Tenant(
                name=f"{user_data.full_name}'s Workspace",
                slug=user_data.email.lower().split("@")[0],
                subscription_tier="free",
                subscription_status="active"
            )
            db.add(tenant)
            db.flush()
        
        # Create user
        hashed_password = get_password_hash(user_data.password)
        user = User(
            email=user_data.email.lower(),
            hashed_password=hashed_password,
            full_name=user_data.full_name,
            tenant_id=tenant.id,
            is_active=True,
            is_verified=False,  # Email verification required
            verification_token=secrets.token_urlsafe(32)
        )
        
        db.add(user)
        db.commit()
        
        # Refresh to get generated IDs
        db.refresh(user)
        db.refresh(tenant)
        
        return user, tenant
    
    @staticmethod
    def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password"""
        user = db.query(User).filter(User.email == email.lower()).first()
        
        if not user:
            return None
        
        if not verify_password(password, user.hashed_password):
            return None
        
        if not user.is_active:
            return None
        
        return user
    
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> Optional[User]:
        """Get user by email"""
        return db.query(User).filter(User.email == email.lower()).first()
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
        """Get user by ID"""
        return db.query(User).filter(User.id == user_id).first()

