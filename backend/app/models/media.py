from sqlalchemy import Column, String, Text, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from .base import BaseModel

class Media(BaseModel):
    """Media model with tenant isolation"""
    __tablename__ = "media"
    
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_url = Column(String(1000), nullable=False)
    file_size = Column(Integer, nullable=False)  # Size in bytes
    file_type = Column(String(50), nullable=False)  # image, video, document
    mime_type = Column(String(100))
    
    # Metadata
    width = Column(Integer)  # For images/videos
    height = Column(Integer)  # For images/videos
    duration = Column(Integer)  # For videos (seconds)
    
    # Processing status
    processing_status = Column(String(50), default="completed")  # pending, processing, completed, failed
    processing_error = Column(Text)
    
    # Foreign keys
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    tenant = relationship("Tenant")
    user = relationship("User")
    
    def __repr__(self):
        return f"<Media(filename={self.filename}, type={self.file_type}, tenant_id={self.tenant_id})>"
