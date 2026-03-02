from sqlalchemy import Column, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class Client(BaseModel):
    """Client model with tenant isolation"""
    __tablename__ = "clients"
    
    name = Column(String(255), nullable=False)
    email = Column(String(255))
    website_url = Column(String(500))
    description = Column(Text)
    
    # Client settings
    timezone = Column(String(50), default="UTC", nullable=False)
    language = Column(String(10), default="en", nullable=False)
    
    # Foreign keys
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="clients")
    posts = relationship("Post", back_populates="client")
    
    def __repr__(self):
        return f"<Client(name={self.name}, tenant_id={self.tenant_id})>"
