from typing import Any, Optional
from datetime import datetime, timezone
import requests

from app.services.publishers.base import BasePublisher, PublishResult, ContentPolicyError, RateLimitError, AuthError
from app.integrations.social.platform_specs import PlatformSpecs
from app.core.config import settings


class InstagramPublisher(BasePublisher):
	platform = "instagram"

	def _create_media_container(self, caption: str, image_url: Optional[str], access_token: str, account_id: str) -> str:
		url = f"https://graph.facebook.com/v18.0/{account_id}/media"
		params = {
			"caption": caption,
			"access_token": access_token,
		}
		if image_url:
			params["image_url"] = image_url
		resp = requests.post(url, data=params, timeout=30)
		if resp.status_code == 200:
			return resp.json().get("id")
		elif resp.status_code in (401, 403):
			raise AuthError(resp.text)
		elif resp.status_code == 429:
			raise RateLimitError("Instagram rate limit hit")
		else:
			raise ContentPolicyError(resp.text)
	
	def _publish_container(self, creation_id: str, access_token: str, account_id: str) -> str:
		url = f"https://graph.facebook.com/v18.0/{account_id}/media_publish"
		params = {
			"creation_id": creation_id,
			"access_token": access_token,
		}
		resp = requests.post(url, data=params, timeout=30)
		if resp.status_code == 200:
			return resp.json().get("id")
		elif resp.status_code in (401, 403):
			raise AuthError(resp.text)
		elif resp.status_code == 429:
			raise RateLimitError("Instagram rate limit hit")
		else:
			raise ContentPolicyError(resp.text)

	def publish(self, post: Any, access_token: str, account_id: str) -> PublishResult:
		"""
		Publish to Instagram business account
		
		Args:
			post: Post object
			access_token: Instagram Graph API access token
			account_id: Instagram business account ID
		"""
		# Validate caption
		validation = PlatformSpecs.validate_content("instagram", "post", {"text": post.content})
		if not validation["valid"]:
			raise ContentPolicyError("; ".join(validation["errors"]))
		
		if not access_token or not account_id:
			raise AuthError("Instagram access token and business account ID required")
		
		# For IG, media is required; pick first media URL if available
		image_url = None
		if post.media_urls and isinstance(post.media_urls, list) and len(post.media_urls) > 0:
			image_url = post.media_urls[0]
		
		if not image_url:
			raise ContentPolicyError("Instagram requires at least one media URL")
		
		creation_id = self._create_media_container(post.content, image_url, access_token, account_id)
		remote_id = self._publish_container(creation_id, access_token, account_id)
		return PublishResult(platform=self.platform, success=True, remote_id=remote_id, metadata={"published_at": datetime.now(timezone.utc).isoformat()})
