from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional, List
import os

class Settings(BaseSettings):
	"""Application settings with environment variable support"""
	
	# Application
	app_name: str = "Marketing Agency Platform"
	app_version: str = "1.0.0"
	debug: bool = False
	environment: str = "development"
	
	# Database
	database_url: str
	database_pool_size: int = 20
	database_max_overflow: int = 40
	database_pool_timeout: int = 30
	database_pool_recycle: int = 3600
	
	# Redis
	redis_url: str
	redis_db: int = 0
	
	# Security
	secret_key: str
	algorithm: str = "HS256"
	access_token_expire_minutes: int = 15
	refresh_token_expire_days: int = 7
	
	# Encryption
	encryption_key: str
	
	# Email
	sendgrid_api_key: Optional[str] = None
	sendgrid_from_email: str = "noreply@marketingplatform.com"
	sendgrid_from_name: str = "Marketing Platform"
	
	# Storage
	storage_backend: str = "local"  # local, minio, s3
	minio_endpoint: Optional[str] = None
	minio_access_key: Optional[str] = None
	minio_secret_key: Optional[str] = None
	minio_bucket: str = "marketing-media"
	
	# AI Services
	gemini_api_key: Optional[str] = None
	ollama_base_url: str = "http://localhost:11434"
	
	# Social Media APIs
	facebook_app_id: Optional[str] = None
	facebook_app_secret: Optional[str] = None
	facebook_page_id: Optional[str] = None
	facebook_page_access_token: Optional[str] = None
	instagram_business_account_id: Optional[str] = None
	instagram_access_token: Optional[str] = None
	linkedin_organization_urn: Optional[str] = None  # e.g., urn:li:organization:123456
	linkedin_access_token: Optional[str] = None
	
	# Monitoring
	sentry_dsn: Optional[str] = None
	prometheus_port: int = 9090
	grafana_port: int = 3000
	
	# Rate Limiting
	rate_limit_storage_url: str
	
	# CORS
	cors_origins: List[str] = ["http://localhost:5173", "http://localhost:3000"]
	
	@field_validator('database_url')
	@classmethod
	def validate_database_url(cls, v):
		if not v:
			raise ValueError('DATABASE_URL is required')
		return v
	
	@field_validator('redis_url')
	@classmethod
	def validate_redis_url(cls, v):
		if not v:
			raise ValueError('REDIS_URL is required')
		return v
	
	@field_validator('secret_key')
	@classmethod
	def validate_secret_key(cls, v):
		if not v or len(v) < 32:
			raise ValueError('SECRET_KEY must be at least 32 characters')
		return v
	
	@field_validator('encryption_key')
	@classmethod
	def validate_encryption_key(cls, v):
		if not v:
			raise ValueError('ENCRYPTION_KEY is required')
		return v
	
	model_config = {
		"env_file": ".env",
		"case_sensitive": False
	}

# Global settings instance
settings = Settings()
