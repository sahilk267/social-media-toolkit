from celery import Task
from app.workers.celery_app import celery_app
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class PostTask(Task):
	"""Base task for post-related operations"""
	
autoretry_for = (Exception,)
	retry_backoff = True
	retry_backoff_max = 600  # up to 10 minutes
	retry_jitter = True
	retry_kwargs = {"max_retries": 3}
	
	def on_success(self, retval, task_id, args, kwargs):
		logger.info(f"Post task {task_id} completed successfully")
	
	def on_failure(self, exc, task_id, args, kwargs, einfo):
		logger.error(f"Post task {task_id} failed: {exc}")

@celery_app.task(base=PostTask)
def process_scheduled_posts():
	"""Process scheduled posts that are ready to be published"""
	from app.core.database import get_db_session
	from app.models.post import Post
	
	with get_db_session() as db:
		# Find posts scheduled for now or earlier
		now = datetime.now(timezone.utc)
		scheduled_posts = db.query(Post).filter(
			Post.status == "scheduled",
			Post.scheduled_at <= now
		).all()
		
		for post in scheduled_posts:
			# Queue post for publishing
			publish_post.delay(post.id, post.tenant_id)
		
		return {"status": "success", "queued": len(scheduled_posts)}

@celery_app.task(base=PostTask, bind=True)
def publish_post(self, post_id: str, tenant_id: str):
	"""Publish post to all configured platforms with retries and per-platform handling"""
	from app.core.database import get_db_session
	from app.core.multi_tenant import TenantContext
	from app.models.post import Post
	from app.models.social_account import SocialAccount
	from app.services.publishers.base import RateLimitError, AuthError, ContentPolicyError
	from app.services.publishers.instagram import InstagramPublisher
	from app.services.publishers.facebook import FacebookPublisher
	from app.services.publishers.linkedin import LinkedInPublisher
	from app.services.social_account_service import SocialAccountService
	
	publishers = {
		"instagram": InstagramPublisher(),
		"facebook": FacebookPublisher(),
		"linkedin": LinkedInPublisher(),
	}
	
	with get_db_session() as db:
		TenantContext.set_tenant(db, tenant_id)
		
		post = db.query(Post).filter(Post.id == post_id).first()
		if not post:
			logger.error(f"Post {post_id} not found")
			return {"status": "error", "message": "Post not found"}
		
		try:
			# Update post status
			post.status = "publishing"
			db.commit()
			
			results = {}
			errors = {}
			account_ids_map = post.account_ids or {}  # Dict: {"facebook": "acc-123", "instagram": "acc-456"}
			
			for platform in post.platforms or []:
				publisher = publishers.get(platform)
				if not publisher:
					logger.warning(f"No publisher configured for platform: {platform}")
					continue
				
				# Get social account for this platform
				social_account_id = account_ids_map.get(platform)
				if social_account_id:
					# Use specified account
					account = SocialAccountService.get_account(db, tenant_id, social_account_id)
				else:
					# Use first active account for this platform
					from app.schemas.social_account import Platform
					try:
						platform_enum = Platform(platform)
					except ValueError:
						logger.warning(f"Invalid platform: {platform}")
						errors[platform] = f"Invalid platform: {platform}"
						continue
					accounts = SocialAccountService.list_accounts(db, tenant_id, platform=platform_enum, active_only=True)
					account = accounts[0] if accounts else None
				
				if not account:
					error_msg = f"No active social account found for platform: {platform}"
					logger.error(error_msg)
					errors[platform] = error_msg
					continue
				
				# Get decrypted token
				access_token = SocialAccountService.get_decrypted_token(db, tenant_id, account.id)
				if not access_token:
					error_msg = f"Failed to decrypt token for account {account.id} (platform: {platform})"
					logger.error(error_msg)
					errors[platform] = error_msg
					continue
				
				try:
					res = publisher.publish(post, access_token, account.account_id)
					results[platform] = {"success": res.success, "remote_id": res.remote_id, "metadata": res.metadata, "account_id": account.id}
				except RateLimitError as e:
					# Retry after backoff (e.g., 1 hour)
					logger.warning(f"Rate limit hit for {platform}, will retry: {e}")
					raise self.retry(exc=e, countdown=3600)
				except AuthError as e:
					logger.error(f"Auth error for {platform}: {e}")
					errors[platform] = str(e)
				except ContentPolicyError as e:
					logger.error(f"Content policy violation for {platform}: {e}")
					errors[platform] = str(e)
				except Exception as e:
					logger.error(f"Unexpected error publishing to {platform}: {e}")
					errors[platform] = str(e)
			
			post.publishing_results = {"results": results, "errors": errors}
			
			if errors and not results:
				post.status = "failed"
				post.error_message = "; ".join(f"{k}: {v}" for k, v in errors.items())
			else:
				post.status = "published"
				post.published_at = datetime.now(timezone.utc)
				db.commit()
				
			logger.info(f"Post {post_id} published with results: {results} errors: {errors}")
			return {"status": post.status, "post_id": post_id, "results": results, "errors": errors}
			
		except Exception as e:
			logger.error(f"Failed to publish post {post_id}: {e}")
			post.status = "failed"
			post.error_message = str(e)
			db.commit()
			raise
