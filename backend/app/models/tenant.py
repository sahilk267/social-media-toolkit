from sqlalchemy import Column, String, Text, Boolean, Integer
from sqlalchemy.orm import relationship
from .base import BaseModel

class Tenant(BaseModel):
    """Tenant model for multi-tenant architecture"""
    __tablename__ = "tenants"
    
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text)
    
    # Subscription information
    subscription_tier = Column(String(50), default="free", nullable=False)
    subscription_status = Column(String(50), default="active", nullable=False)
    
    # Limits based on subscription tier
    max_users = Column(Integer, default=1, nullable=False)
    max_clients = Column(Integer, default=5, nullable=False)
    max_posts_per_day = Column(Integer, default=10, nullable=False)
    storage_quota_gb = Column(Integer, default=1, nullable=False)
    
    # Settings
    timezone = Column(String(50), default="UTC", nullable=False)
    language = Column(String(10), default="en", nullable=False)
    
    # Billing
    stripe_customer_id = Column(String(255))
    billing_email = Column(String(255))
    
    # Relationships
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    clients = relationship("Client", back_populates="tenant", cascade="all, delete-orphan")
    posts = relationship("Post", back_populates="tenant", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Tenant(name={self.name}, slug={self.slug}, tier={self.subscription_tier})>"
