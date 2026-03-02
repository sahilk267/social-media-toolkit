from typing import List, Optional, Tuple, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.post import Post
from app.core.multi_tenant import TenantContext
from app.integrations.social.platform_specs import PlatformSpecs
from app.schemas.post import PostCreate, PostUpdate
from app.workers.tasks.post_tasks import publish_post as publish_post_task


class PostService:
	"""Business logic for posts"""
	
	@staticmethod
	def validate_platform_content(title: str, content: str, platforms: List[str]) -> Tuple[bool, List[str]]:
		"""Validate content for requested platforms using PlatformSpecs"""
		errors: List[str] = []
		for platform in platforms:
			# Choose content type per platform
			content_type = "post" if platform != "twitter" else "tweet"
			payload = {"text": content}
			result = PlatformSpecs.validate_content(platform, content_type, payload)
			if not result.get("valid"):
				errors.extend(result.get("errors", []))
		return len(errors) == 0, errors
	
	@staticmethod
	def create_post(db: Session, tenant_id: str, user_id: str, data: PostCreate) -> Post:
		"""Create a new post with validation and RLS context"""
		TenantContext.set_tenant(db, tenant_id)
		is_valid, errors = PostService.validate_platform_content(data.title, data.content, data.platforms)
		if not is_valid:
			raise ValueError("; ".join(errors))
		post = Post(
			tenant_id=tenant_id,
			user_id=user_id,
			title=data.title,
			content=data.content,
			status="scheduled" if data.scheduled_at else "draft",
			scheduled_at=data.scheduled_at,
			platforms=data.platforms,
			account_ids=data.account_ids,
			media_urls=data.media_urls,
		)
		db.add(post)
		db.commit()
		db.refresh(post)
		return post
	
	@staticmethod
	def get_post(db: Session, tenant_id: str, post_id: str) -> Optional[Post]:
		TenantContext.set_tenant(db, tenant_id)
		return db.query(Post).filter(Post.id == post_id).first()
	
	@staticmethod
	def list_posts(db: Session, tenant_id: str, page: int = 1, page_size: int = 20) -> Tuple[List[Post], int]:
		TenantContext.set_tenant(db, tenant_id)
		query = db.query(Post).order_by(Post.created_at.desc())
		total = query.count()
		items = query.limit(page_size).offset((page - 1) * page_size).all()
		return items, total
	
	@staticmethod
	def update_post(db: Session, tenant_id: str, post_id: str, data: PostUpdate) -> Optional[Post]:
		TenantContext.set_tenant(db, tenant_id)
		post = db.query(Post).filter(Post.id == post_id).first()
		if not post:
			return None
		if data.title is not None:
			post.title = data.title
		if data.content is not None:
			post.content = data.content
		if data.platforms is not None:
			post.platforms = data.platforms
		if data.account_ids is not None:
			post.account_ids = data.account_ids
		if data.media_urls is not None:
			post.media_urls = data.media_urls
		if data.scheduled_at is not None:
			post.scheduled_at = data.scheduled_at
		if data.status is not None:
			post.status = data.status
		post.updated_at = datetime.now(timezone.utc)
		db.commit()
		db.refresh(post)
		return post
	
	@staticmethod
	def delete_post(db: Session, tenant_id: str, post_id: str) -> bool:
		TenantContext.set_tenant(db, tenant_id)
		post = db.query(Post).filter(Post.id == post_id).first()
		if not post:
			return False
		db.delete(post)
		db.commit()
		return True
	
	@staticmethod
	def schedule_post(db: Session, tenant_id: str, post_id: str, when: datetime) -> Optional[Post]:
		"""Schedule a post for a future time"""
		TenantContext.set_tenant(db, tenant_id)
		post = db.query(Post).filter(Post.id == post_id).first()
		if not post:
			return None
		post.scheduled_at = when
		post.status = "scheduled"
		post.updated_at = datetime.now(timezone.utc)
		db.commit()
		db.refresh(post)
		return post
	
	@staticmethod
	def publish_post(db: Session, tenant_id: str, post_id: str) -> bool:
		"""Enqueue post for publishing via Celery"""
		TenantContext.set_tenant(db, tenant_id)
		post = db.query(Post).filter(Post.id == post_id).first()
		if not post:
			return False
		# Mark as publishing and enqueue task
		post.status = "publishing"
		post.updated_at = datetime.now(timezone.utc)
		db.commit()
		publish_post_task.delay(str(post.id), str(tenant_id))
		return True
