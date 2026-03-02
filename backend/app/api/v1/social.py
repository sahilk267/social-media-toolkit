"""
Social Account Management API
Handles OAuth flows and account CRUD operations
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.multi_tenant import TenantContext
from app.models.user import User
from app.schemas.social_account import (
	SocialAccountCreate,
	SocialAccountUpdate,
	SocialAccountResponse,
	SocialAccountListResponse,
	OAuthConnectRequest,
	OAuthConnectResponse,
	OAuthCallbackRequest,
	Platform
)
from app.services.social_account_service import SocialAccountService

router = APIRouter(prefix="/social", tags=["Social Accounts"])


@router.get("/accounts", response_model=SocialAccountListResponse)
async def list_social_accounts(
	platform: Optional[Platform] = Query(None, description="Filter by platform"),
	active_only: bool = Query(True, description="Only return active accounts"),
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	"""
	List all connected social accounts for the current tenant
	"""
	TenantContext.set_tenant(str(current_user.tenant_id))
	
	accounts = SocialAccountService.list_accounts(
		db,
		str(current_user.tenant_id),
		platform=platform,
		active_only=active_only
	)
	
	return SocialAccountListResponse(
		items=[SocialAccountResponse.model_validate(acc) for acc in accounts],
		total=len(accounts)
	)


@router.get("/accounts/{account_id}", response_model=SocialAccountResponse)
async def get_social_account(
	account_id: str,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	"""
	Get a specific social account by ID
	"""
	TenantContext.set_tenant(str(current_user.tenant_id))
	
	account = SocialAccountService.get_account(db, str(current_user.tenant_id), account_id)
	if not account:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail="Social account not found"
		)
	
	return SocialAccountResponse.model_validate(account)


@router.post("/accounts", response_model=SocialAccountResponse, status_code=status.HTTP_201_CREATED)
async def create_social_account(
	account_data: SocialAccountCreate,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	"""
	Manually create a social account (for testing or direct token input)
	Note: For production, use OAuth flow via /connect endpoint
	"""
	TenantContext.set_tenant(str(current_user.tenant_id))
	
	try:
		account = SocialAccountService.create_account(
			db,
			str(current_user.tenant_id),
			account_data
		)
		return SocialAccountResponse.model_validate(account)
	except ValueError as e:
		raise HTTPException(
			status_code=status.HTTP_400_BAD_REQUEST,
			detail=str(e)
		)


@router.patch("/accounts/{account_id}", response_model=SocialAccountResponse)
async def update_social_account(
	account_id: str,
	update_data: SocialAccountUpdate,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	"""
	Update a social account (name, status, tokens, etc.)
	"""
	TenantContext.set_tenant(str(current_user.tenant_id))
	
	account = SocialAccountService.update_account(
		db,
		str(current_user.tenant_id),
		account_id,
		update_data
	)
	
	if not account:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail="Social account not found"
		)
	
	return SocialAccountResponse.model_validate(account)


@router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_social_account(
	account_id: str,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	"""
	Disconnect/delete a social account
	"""
	TenantContext.set_tenant(str(current_user.tenant_id))
	
	success = SocialAccountService.delete_account(
		db,
		str(current_user.tenant_id),
		account_id
	)
	
	if not success:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail="Social account not found"
		)
	
	return None


@router.post("/connect", response_model=OAuthConnectResponse)
async def initiate_oauth_connect(
	request: OAuthConnectRequest,
	current_user: User = Depends(get_current_user)
):
	"""
	Initiate OAuth connection flow
	Returns authorization URL that user should redirect to
	"""
	try:
		state = SocialAccountService.generate_oauth_state()
		authorization_url = SocialAccountService.get_oauth_authorization_url(
			request.platform,
			state,
			request.redirect_uri
		)
		
		return OAuthConnectResponse(
			authorization_url=authorization_url,
			state=state
		)
	except ValueError as e:
		raise HTTPException(
			status_code=status.HTTP_400_BAD_REQUEST,
			detail=str(e)
		)


@router.post("/callback/{platform}")
async def oauth_callback(
	platform: Platform,
	callback_data: OAuthCallbackRequest,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	"""
	Handle OAuth callback after user authorizes
	This endpoint exchanges authorization code for access token and saves account
	
	Note: This is a simplified version. In production, you'd:
	1. Exchange code for token via platform API
	2. Fetch account details (name, ID, etc.)
	3. Save encrypted tokens to database
	
	For now, this endpoint expects the token exchange to happen client-side
	and the tokens to be sent via /accounts POST endpoint
	"""
	TenantContext.set_tenant(str(current_user.tenant_id))
	
	# TODO: Implement full OAuth token exchange
	# For now, return instructions
	return {
		"message": "OAuth callback received. Please use /accounts POST endpoint to save tokens.",
		"platform": platform.value,
		"code": callback_data.code,
		"state": callback_data.state,
		"note": "In production, exchange code for token server-side and save via create_social_account"
	}

