from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Dict, Any
from datetime import datetime


class PostBase(BaseModel):
	"""Base fields for Post"""
	title: str = Field(..., min_length=1, max_length=500)
	content: str = Field(..., min_length=1)
	platforms: List[str] = Field(default_factory=list)
	account_ids: Optional[Dict[str, str]] = Field(None, description="Map platform -> social_account_id, e.g., {'facebook': 'acc-123'}")
	media_urls: Optional[List[str]] = None
	client_id: Optional[str] = None

	@field_validator("platforms")
	@classmethod
	def validate_platforms(cls, v: List[str]) -> List[str]:
		allowed = [
			"instagram", "facebook", "twitter", "linkedin", "youtube", "pinterest", "tiktok"
		]
		for p in v:
			if p not in allowed:
				raise ValueError(f"Invalid platform: {p}")
		return v


class PostCreate(PostBase):
	"""Schema for creating a post"""
	scheduled_at: Optional[datetime] = None


class PostUpdate(BaseModel):
	"""Schema for updating a post"""
	title: Optional[str] = Field(None, min_length=1, max_length=500)
	content: Optional[str] = Field(None, min_length=1)
	platforms: Optional[List[str]] = None
	account_ids: Optional[Dict[str, str]] = None
	media_urls: Optional[List[str]] = None
	scheduled_at: Optional[datetime] = None
	status: Optional[str] = Field(None, pattern="^(draft|scheduled|published|failed)$")


class PostResponse(BaseModel):
	"""Schema for returning a post"""
	id: str
	tenant_id: str
	user_id: str
	title: str
	content: str
	status: str
	scheduled_at: Optional[datetime]
	published_at: Optional[datetime]
	platforms: List[str]
	account_ids: Optional[Dict[str, str]] = None
	media_urls: Optional[List[str]]
	publishing_results: Optional[Dict[str, Any]]
	error_message: Optional[str]
	created_at: datetime
	updated_at: datetime

	model_config = {"from_attributes": True}


class PaginatedPostsResponse(BaseModel):
	"""Paginated response for posts"""
	items: List[PostResponse]
	total: int
	page: int
	page_size: int
