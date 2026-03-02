from typing import Any
from datetime import datetime, timezone
import requests

from app.services.publishers.base import BasePublisher, PublishResult, ContentPolicyError, RateLimitError, AuthError
from app.integrations.social.platform_specs import PlatformSpecs
from app.core.config import settings


class FacebookPublisher(BasePublisher):
	platform = "facebook"

	def publish(self, post: Any, access_token: str, account_id: str) -> PublishResult:
		"""
		Publish to Facebook page
		
		Args:
			post: Post object
			access_token: Facebook page access token
			account_id: Facebook page ID
		"""
		validation = PlatformSpecs.validate_content("facebook", "post", {"text": post.content})
		if not validation["valid"]:
			raise ContentPolicyError("; ".join(validation["errors"]))
		
		if not access_token or not account_id:
			raise AuthError("Facebook access token and page ID required")
		
		url = f"https://graph.facebook.com/v18.0/{account_id}/feed"
		payload = {
			"message": post.content,
			"access_token": access_token,
		}
		resp = requests.post(url, data=payload, timeout=30)
		if resp.status_code == 200:
			data = resp.json()
			remote_id = data.get("id")
			return PublishResult(platform=self.platform, success=True, remote_id=remote_id, metadata={"published_at": datetime.now(timezone.utc).isoformat()})
		elif resp.status_code == 400:
			raise ContentPolicyError(resp.text)
		elif resp.status_code == 401 or resp.status_code == 403:
			raise AuthError(resp.text)
		elif resp.status_code == 429:
			raise RateLimitError("Facebook rate limit hit")
		else:
			resp.raise_for_status()
