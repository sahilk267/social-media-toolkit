"""
Token encryption service for securely storing social media access tokens
Uses Fernet (symmetric encryption) from cryptography library
"""
from cryptography.fernet import Fernet
from app.core.config import settings
import base64
import hashlib
import logging

logger = logging.getLogger(__name__)

class TokenEncryptionService:
	"""Service for encrypting and decrypting social media tokens"""
	
	@staticmethod
	def _get_key() -> bytes:
		"""
		Derive encryption key from settings.encryption_key
		Uses SHA256 to ensure 32-byte key for Fernet
		"""
		key_material = settings.encryption_key.encode()
		# Use SHA256 to get exactly 32 bytes
		key_hash = hashlib.sha256(key_material).digest()
		# Fernet requires base64-encoded 32-byte key
		return base64.urlsafe_b64encode(key_hash)
	
	@staticmethod
	def encrypt_token(token: str) -> str:
		"""
		Encrypt a token string
		
		Args:
			token: Plain text token to encrypt
			
		Returns:
			Encrypted token as base64 string
		"""
		if not token:
			raise ValueError("Token cannot be empty")
		
		try:
			key = TokenEncryptionService._get_key()
			fernet = Fernet(key)
			encrypted = fernet.encrypt(token.encode())
			return encrypted.decode()
		except Exception as e:
			logger.error(f"Failed to encrypt token: {e}")
			raise ValueError(f"Token encryption failed: {str(e)}")
	
	@staticmethod
	def decrypt_token(encrypted_token: str) -> str:
		"""
		Decrypt an encrypted token string
		
		Args:
			encrypted_token: Encrypted token as base64 string
			
		Returns:
			Decrypted plain text token
		"""
		if not encrypted_token:
			raise ValueError("Encrypted token cannot be empty")
		
		try:
			key = TokenEncryptionService._get_key()
			fernet = Fernet(key)
			decrypted = fernet.decrypt(encrypted_token.encode())
			return decrypted.decode()
		except Exception as e:
			logger.error(f"Failed to decrypt token: {e}")
			raise ValueError(f"Token decryption failed: {str(e)}")

