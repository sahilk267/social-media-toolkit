from typing import Dict, Any
from dataclasses import dataclass


class RateLimitError(Exception):
	"""Raised when platform rate limit is hit"""
	pass


class AuthError(Exception):
	"""Raised when authentication or token issues occur"""
	pass


class ContentPolicyError(Exception):
	"""Raised when content violates platform policies"""
	pass


@dataclass
class PublishResult:
	platform: str
	success: bool
	remote_id: str | None = None
	error: str | None = None
	metadata: Dict[str, Any] | None = None


class BasePublisher:
	"""Abstract publisher interface"""
	platform: str

	def publish(self, post: Any, access_token: str, account_id: str) -> PublishResult:  # pragma: no cover
		"""
		Publish a post to the platform
		
		Args:
			post: Post object to publish
			access_token: Decrypted access token for the account
			account_id: Platform-specific account ID (page ID, org URN, etc.)
			
		Returns:
			PublishResult with success status and remote ID
		"""
		raise NotImplementedError
