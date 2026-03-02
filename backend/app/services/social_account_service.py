"""
Service for managing social media account connections
Handles OAuth flows, token storage, and account management
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import secrets
import logging
import urllib.parse

from app.models.social_account import SocialAccount
from app.schemas.social_account import SocialAccountCreate, SocialAccountUpdate, Platform
from app.services.token_encryption import TokenEncryptionService
from app.core.config import settings

logger = logging.getLogger(__name__)


class SocialAccountService:
	"""Service for social account management"""
	
	@staticmethod
	def create_account(
		db: Session,
		tenant_id: str,
		account_data: SocialAccountCreate
	) -> SocialAccount:
		"""
		Create a new social account with encrypted tokens
		
		Args:
			db: Database session
			tenant_id: Tenant ID
			account_data: Account creation data
			
		Returns:
			Created SocialAccount
		"""
		# Check if account already exists for this tenant + platform + account_id
		existing = db.query(SocialAccount).filter(
			and_(
				SocialAccount.tenant_id == tenant_id,
				SocialAccount.platform == account_data.platform.value,
				SocialAccount.account_id == account_data.account_id,
				SocialAccount.is_deleted == False
			)
		).first()
		
		if existing:
			# Update existing account instead of creating duplicate
			return SocialAccountService.update_account(
				db, tenant_id, existing.id, SocialAccountUpdate(
					account_name=account_data.account_name,
					access_token=account_data.access_token,
					refresh_token=account_data.refresh_token,
					token_expires_at=account_data.token_expires_at,
					metadata=account_data.metadata,
					is_active=account_data.is_active
				)
			)
		
		# Encrypt tokens
		encrypted_access_token = TokenEncryptionService.encrypt_token(account_data.access_token)
		encrypted_refresh_token = None
		if account_data.refresh_token:
			encrypted_refresh_token = TokenEncryptionService.encrypt_token(account_data.refresh_token)
		
		# Create account
		account = SocialAccount(
			tenant_id=tenant_id,
			platform=account_data.platform.value,
			account_id=account_data.account_id,
			account_name=account_data.account_name,
			access_token_encrypted=encrypted_access_token,
			refresh_token_encrypted=encrypted_refresh_token,
			token_expires_at=account_data.token_expires_at,
			last_token_refresh=datetime.now(timezone.utc),
			metadata=account_data.metadata or {},
			is_active=account_data.is_active
		)
		
		db.add(account)
		db.commit()
		db.refresh(account)
		
		logger.info(f"Created social account: {account.id} for tenant {tenant_id}, platform {account_data.platform.value}")
		return account
	
	@staticmethod
	def get_account(
		db: Session,
		tenant_id: str,
		account_id: str
	) -> Optional[SocialAccount]:
		"""Get a social account by ID"""
		return db.query(SocialAccount).filter(
			and_(
				SocialAccount.id == account_id,
				SocialAccount.tenant_id == tenant_id,
				SocialAccount.is_deleted == False
			)
		).first()
	
	@staticmethod
	def list_accounts(
		db: Session,
		tenant_id: str,
		platform: Optional[Platform] = None,
		active_only: bool = True
	) -> List[SocialAccount]:
		"""
		List all social accounts for a tenant
		
		Args:
			db: Database session
			tenant_id: Tenant ID
			platform: Optional platform filter
			active_only: Only return active accounts
			
		Returns:
			List of SocialAccount
		"""
		query = db.query(SocialAccount).filter(
			and_(
				SocialAccount.tenant_id == tenant_id,
				SocialAccount.is_deleted == False
			)
		)
		
		if platform:
			query = query.filter(SocialAccount.platform == platform.value)
		
		if active_only:
			query = query.filter(SocialAccount.is_active == True)
		
		return query.order_by(SocialAccount.created_at.desc()).all()
	
	@staticmethod
	def update_account(
		db: Session,
		tenant_id: str,
		account_id: str,
		update_data: SocialAccountUpdate
	) -> Optional[SocialAccount]:
		"""Update a social account"""
		account = SocialAccountService.get_account(db, tenant_id, account_id)
		if not account:
			return None
		
		# Update fields
		if update_data.account_name is not None:
			account.account_name = update_data.account_name
		if update_data.is_active is not None:
			account.is_active = update_data.is_active
		if update_data.metadata is not None:
			account.metadata = update_data.metadata
		
		# Update tokens if provided
		if update_data.access_token:
			account.access_token_encrypted = TokenEncryptionService.encrypt_token(update_data.access_token)
			account.last_token_refresh = datetime.now(timezone.utc)
		if update_data.refresh_token is not None:
			if update_data.refresh_token:
				account.refresh_token_encrypted = TokenEncryptionService.encrypt_token(update_data.refresh_token)
			else:
				account.refresh_token_encrypted = None
		if update_data.token_expires_at is not None:
			account.token_expires_at = update_data.token_expires_at
		
		db.commit()
		db.refresh(account)
		
		logger.info(f"Updated social account: {account_id}")
		return account
	
	@staticmethod
	def delete_account(
		db: Session,
		tenant_id: str,
		account_id: str
	) -> bool:
		"""Soft delete a social account"""
		account = SocialAccountService.get_account(db, tenant_id, account_id)
		if not account:
			return False
		
		account.is_deleted = True
		account.is_active = False
		db.commit()
		
		logger.info(f"Deleted social account: {account_id}")
		return True
	
	@staticmethod
	def get_decrypted_token(
		db: Session,
		tenant_id: str,
		account_id: str
	) -> Optional[str]:
		"""
		Get decrypted access token for an account
		Used by publishers to get tokens
		
		Args:
			db: Database session
			tenant_id: Tenant ID
			account_id: Social account ID
			
		Returns:
			Decrypted access token or None
		"""
		account = SocialAccountService.get_account(db, tenant_id, account_id)
		if not account or not account.is_active:
			return None
		
		try:
			return TokenEncryptionService.decrypt_token(account.access_token_encrypted)
		except Exception as e:
			logger.error(f"Failed to decrypt token for account {account_id}: {e}")
			return None
	
	@staticmethod
	def generate_oauth_state() -> str:
		"""Generate a secure random state for OAuth flow"""
		return secrets.token_urlsafe(32)
	
	@staticmethod
	def get_oauth_authorization_url(
		platform: Platform,
		state: str,
		redirect_uri: Optional[str] = None
	) -> str:
		"""
		Generate OAuth authorization URL for a platform
		
		Args:
			platform: Social media platform
			state: OAuth state token
			redirect_uri: Optional custom redirect URI
			
		Returns:
			Authorization URL
		"""
		base_url = settings.cors_origins[0] if settings.cors_origins else "http://localhost:5173"
		default_redirect = f"{base_url}/api/v1/social/callback/{platform.value}"
		redirect_uri = redirect_uri or default_redirect
		
		if platform == Platform.FACEBOOK:
			if not settings.facebook_app_id:
				raise ValueError("Facebook App ID not configured")
			
			params = {
				"client_id": settings.facebook_app_id,
				"redirect_uri": redirect_uri,
				"state": state,
				"scope": "pages_manage_posts,pages_read_engagement,business_management,instagram_basic,instagram_content_publish",
				"response_type": "code"
			}
			return f"https://www.facebook.com/v18.0/dialog/oauth?{urllib.parse.urlencode(params)}"
		
		elif platform == Platform.INSTAGRAM:
			# Instagram uses Facebook OAuth
			return SocialAccountService.get_oauth_authorization_url(Platform.FACEBOOK, state, redirect_uri)
		
		elif platform == Platform.LINKEDIN:
			if not settings.linkedin_organization_urn:
				raise ValueError("LinkedIn configuration not found")
			# LinkedIn OAuth requires client_id from settings (would need linkedin_client_id)
			# For now, return placeholder
			params = {
				"response_type": "code",
				"client_id": "REQUIRED",  # Would need linkedin_client_id in config
				"redirect_uri": redirect_uri,
				"state": state,
				"scope": "w_member_social"
			}
			return f"https://www.linkedin.com/oauth/v2/authorization?{urllib.parse.urlencode(params)}"
		
		else:
			raise ValueError(f"OAuth not implemented for platform: {platform.value}")

