from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.multi_tenant import TenantContext
from app.schemas.post import PostCreate, PostUpdate, PostResponse, PaginatedPostsResponse
from app.services.post_service import PostService
from app.models.user import User

router = APIRouter()


@router.get("/", response_model=PaginatedPostsResponse)
async def list_posts(
	page: int = Query(1, ge=1),
	page_size: int = Query(20, ge=1, le=100),
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	items, total = PostService.list_posts(db, str(current_user.tenant_id), page, page_size)
	return PaginatedPostsResponse(
		items=[PostResponse.model_validate(p) for p in items],
		total=total,
		page=page,
		page_size=page_size,
	)


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(
	post_id: str,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	post = PostService.get_post(db, str(current_user.tenant_id), post_id)
	if not post:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
	return PostResponse.model_validate(post)


@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
	payload: PostCreate,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	try:
		post = PostService.create_post(db, str(current_user.tenant_id), str(current_user.id), payload)
		return PostResponse.model_validate(post)
	except ValueError as e:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/{post_id}", response_model=PostResponse)
async def update_post(
	post_id: str,
	payload: PostUpdate,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	post = PostService.update_post(db, str(current_user.tenant_id), post_id, payload)
	if not post:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
	return PostResponse.model_validate(post)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
	post_id: str,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	ok = PostService.delete_post(db, str(current_user.tenant_id), post_id)
	if not ok:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
	return None


@router.post("/{post_id}/schedule", response_model=PostResponse)
async def schedule_post(
	post_id: str,
	when: datetime,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	post = PostService.schedule_post(db, str(current_user.tenant_id), post_id, when)
	if not post:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
	return PostResponse.model_validate(post)


@router.post("/{post_id}/publish", status_code=status.HTTP_202_ACCEPTED)
async def publish_post(
	post_id: str,
	db: Session = Depends(get_db),
	current_user: User = Depends(get_current_user)
):
	ok = PostService.publish_post(db, str(current_user.tenant_id), post_id)
	if not ok:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
	return {"status": "queued"}
