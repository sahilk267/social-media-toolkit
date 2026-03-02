from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum

class Platform(str, Enum):
	"""Supported social media platforms"""
	FACEBOOK = "facebook"
	INSTAGRAM = "instagram"
	LINKEDIN = "linkedin"
	TWITTER = "twitter"  # Optional, for future
	YOUTUBE = "youtube"  # Future
	TIKTOK = "tiktok"  # Future

class SocialAccountBase(BaseModel):
	"""Base schema for social account"""
	platform: Platform
	account_id: str = Field(..., min_length=1, max_length=255)
	account_name: str = Field(..., min_length=1, max_length=255)
	is_active: bool = True

class SocialAccountCreate(SocialAccountBase):
	"""Schema for creating a social account (with tokens)"""
	access_token: str = Field(..., min_length=1)
	refresh_token: Optional[str] = None
	token_expires_at: Optional[datetime] = None
	metadata: Optional[Dict[str, Any]] = None

class SocialAccountUpdate(BaseModel):
	"""Schema for updating a social account"""
	account_name: Optional[str] = Field(None, min_length=1, max_length=255)
	is_active: Optional[bool] = None
	access_token: Optional[str] = None
	refresh_token: Optional[str] = None
	token_expires_at: Optional[datetime] = None
	metadata: Optional[Dict[str, Any]] = None

class SocialAccountResponse(SocialAccountBase):
	"""Schema for social account response (tokens excluded for security)"""
	id: str
	tenant_id: str
	created_at: datetime
	updated_at: datetime
	is_verified: bool
	token_expires_at: Optional[datetime] = None
	last_token_refresh: Optional[datetime] = None
	metadata: Optional[Dict[str, Any]] = None
	
	model_config = {"from_attributes": True}

class SocialAccountListResponse(BaseModel):
	"""Response for listing social accounts"""
	items: List[SocialAccountResponse]
	total: int

class OAuthConnectRequest(BaseModel):
	"""Request to initiate OAuth connection"""
	platform: Platform
	redirect_uri: Optional[str] = None  # Optional custom redirect URI

class OAuthCallbackRequest(BaseModel):
	"""Request for OAuth callback"""
	code: str
	state: str
	platform: Platform

class OAuthConnectResponse(BaseModel):
	"""Response with OAuth authorization URL"""
	authorization_url: str
	state: str  # State token for CSRF protection

