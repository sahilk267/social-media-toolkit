from typing import Any
from datetime import datetime, timezone
import requests

from app.services.publishers.base import BasePublisher, PublishResult, ContentPolicyError, RateLimitError, AuthError
from app.integrations.social.platform_specs import PlatformSpecs
from app.core.config import settings


class LinkedInPublisher(BasePublisher):
	platform = "linkedin"

	def publish(self, post: Any, access_token: str, account_id: str) -> PublishResult:
		"""
		Publish to LinkedIn organization
		
		Args:
			post: Post object
			access_token: LinkedIn bearer token
			account_id: LinkedIn organization URN (e.g., urn:li:organization:123456)
		"""
		validation = PlatformSpecs.validate_content("linkedin", "post", {"text": post.content})
		if not validation["valid"]:
			raise ContentPolicyError("; ".join(validation["errors"]))
		
		if not access_token or not account_id:
			raise AuthError("LinkedIn access token and organization URN required")
		
		url = "https://api.linkedin.com/v2/ugcPosts"
		headers = {
			"Authorization": f"Bearer {access_token}",
			"X-Restli-Protocol-Version": "2.0.0",
			"Content-Type": "application/json",
		}
		payload = {
			"author": account_id,
			"lifecycleState": "PUBLISHED",
			"specificContent": {
				"com.linkedin.ugc.ShareContent": {
					"shareCommentary": {"text": post.content},
					"shareMediaCategory": "NONE"
				}
			},
			"visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}
		}
		resp = requests.post(url, json=payload, headers=headers, timeout=30)
		if resp.status_code in (200, 201):
			remote_id = resp.json().get("id")
			return PublishResult(platform=self.platform, success=True, remote_id=remote_id, metadata={"published_at": datetime.now(timezone.utc).isoformat()})
		elif resp.status_code in (401, 403):
			raise AuthError(resp.text)
		elif resp.status_code == 429:
			raise RateLimitError("LinkedIn rate limit hit")
		else:
			raise ContentPolicyError(resp.text)
