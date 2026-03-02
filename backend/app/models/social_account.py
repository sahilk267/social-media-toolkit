from sqlalchemy import Column, String, DateTime, Boolean, Text, JSON
from sqlalchemy.sql import func
from datetime import datetime
from app.models.base import BaseModel

class SocialAccount(BaseModel):
	"""Social media account connected to a tenant"""
	__tablename__ = "social_accounts"
	
	# Platform identification
	platform = Column(String(50), nullable=False, index=True)  # facebook, instagram, linkedin, twitter, etc.
	account_id = Column(String(255), nullable=False)  # Platform-specific account ID (page ID, org URN, etc.)
	account_name = Column(String(255), nullable=False)  # Display name (e.g., "My Facebook Page")
	
	# Encrypted tokens (stored as encrypted strings)
	access_token_encrypted = Column(Text, nullable=False)  # Encrypted access token
	refresh_token_encrypted = Column(Text, nullable=True)  # Encrypted refresh token (if available)
	
	# Token metadata
	token_expires_at = Column(DateTime, nullable=True)  # When token expires (if applicable)
	last_token_refresh = Column(DateTime, nullable=True)  # Last time token was refreshed
	
	# Account metadata (JSON)
	metadata = Column(JSON, nullable=True)  # Platform-specific data (profile pic, followers, etc.)
	
	# Status
	is_active = Column(Boolean, default=True, nullable=False, index=True)  # Can be disabled without deleting
	is_verified = Column(Boolean, default=False, nullable=False)  # Whether account is verified on platform
	
	# OAuth state (for connection flow)
	oauth_state = Column(String(255), nullable=True)  # Temporary state for OAuth flow
	
	def __repr__(self):
		return f"<SocialAccount(id={self.id}, platform={self.platform}, account_name={self.account_name}, tenant_id={self.tenant_id})>"

