from sqlalchemy import Column, String, Text, Boolean, ForeignKey, JSON, DateTime, Integer
from sqlalchemy.orm import relationship
from .base import BaseModel

class Post(BaseModel):
    """Post model with tenant isolation"""
    __tablename__ = "posts"
    
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    
    # Post status
    status = Column(String(50), default="draft", nullable=False)  # draft, scheduled, published, failed
    
    # Scheduling
    scheduled_at = Column(DateTime)
    published_at = Column(DateTime)
    
    # Platforms
    platforms = Column(JSON, nullable=False)  # List of platforms to publish to
    
    # Account selection (optional - if not provided, uses default account per platform)
    account_ids = Column(JSON)  # Dict mapping platform -> social_account_id, e.g., {"facebook": "acc-123", "instagram": "acc-456"}
    
    # Media
    media_urls = Column(JSON)  # List of media URLs
    
    # Publishing results
    publishing_results = Column(JSON)  # Results from each platform
    
    # Error handling
    error_message = Column(Text)
    retry_count = Column(Integer, default=0)
    
    # Foreign keys
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False)
    client_id = Column(String, ForeignKey("clients.id"))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="posts")
    client = relationship("Client", back_populates="posts")
    user = relationship("User")
    
    def __repr__(self):
        return f"<Post(title={self.title}, status={self.status}, tenant_id={self.tenant_id})>"
