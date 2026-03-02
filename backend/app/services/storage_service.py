from typing import Optional, BinaryIO
import os
import mimetypes
from pathlib import Path
import hashlib
from PIL import Image
import boto3
from botocore.exceptions import ClientError
import logging
from app.core.config import settings
from app.core.monitoring import track_storage_usage

logger = logging.getLogger(__name__)

class StorageService:
    """Storage management with quota enforcement and file validation"""
    
    # Storage quotas per tier (in bytes)
    STORAGE_QUOTAS = {
        "free": 1 * 1024 * 1024 * 1024,      # 1 GB
        "starter": 10 * 1024 * 1024 * 1024,  # 10 GB
        "professional": 50 * 1024 * 1024 * 1024,  # 50 GB
        "agency": 200 * 1024 * 1024 * 1024,  # 200 GB
    }
    
    # File size limits per type (in bytes)
    FILE_SIZE_LIMITS = {
        "image": 10 * 1024 * 1024,   # 10 MB
        "video": 500 * 1024 * 1024,  # 500 MB
        "document": 20 * 1024 * 1024,  # 20 MB
    }
    
    # Allowed file formats
    ALLOWED_FORMATS = {
        "image": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"],
        "video": [".mp4", ".mov", ".avi", ".webm", ".mkv"],
        "document": [".pdf", ".doc", ".docx", ".txt", ".csv"]
    }
    
    def __init__(self):
        self.storage_backend = settings.storage_backend
        
        if self.storage_backend == "s3":
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
                region_name=os.getenv("AWS_REGION", "us-east-1")
            )
            self.bucket_name = os.getenv("AWS_S3_BUCKET")
        elif self.storage_backend == "minio":
            self.s3_client = boto3.client(
                's3',
                endpoint_url=settings.minio_endpoint,
                aws_access_key_id=settings.minio_access_key,
                aws_secret_access_key=settings.minio_secret_key
            )
            self.bucket_name = settings.minio_bucket
        else:
            self.local_storage_path = Path("media_storage")
            self.local_storage_path.mkdir(exist_ok=True)
    
    async def check_quota(self, tenant_id: str, tenant_tier: str) -> dict:
        """Check if tenant has storage quota available"""
        current_usage = await self.get_usage(tenant_id)
        quota = self.STORAGE_QUOTAS[tenant_tier]
        
        return {
            "current_usage_bytes": current_usage,
            "quota_bytes": quota,
            "available_bytes": quota - current_usage,
            "usage_percentage": (current_usage / quota) * 100,
            "has_space": current_usage < quota
        }
    
    async def get_usage(self, tenant_id: str) -> int:
        """Get current storage usage for tenant in bytes"""
        # Query database for total file sizes
        from sqlalchemy import func
        from app.core.database import get_db_session
        from app.models.media import Media
        
        with get_db_session() as db:
            total = db.query(func.sum(Media.file_size)).filter(
                Media.tenant_id == tenant_id
            ).scalar()
            
            return total or 0
    
    def validate_file(self, file: BinaryIO, filename: str, file_type: str) -> dict:
        """Validate file size, format, and content"""
        # Get file extension
        ext = Path(filename).suffix.lower()
        
        # Validate format
        if ext not in self.ALLOWED_FORMATS.get(file_type, []):
            raise ValueError(f"File format {ext} not allowed for {file_type}")
        
        # Get file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        
        # Validate size
        max_size = self.FILE_SIZE_LIMITS.get(file_type, 10 * 1024 * 1024)
        if file_size > max_size:
            raise ValueError(
                f"File size {file_size} exceeds limit {max_size} for {file_type}"
            )
        
        # Validate MIME type
        mime_type, _ = mimetypes.guess_type(filename)
        
        # Additional validation for images
        if file_type == "image":
            try:
                img = Image.open(file)
                img.verify()
                file.seek(0)
                
                return {
                    "valid": True,
                    "file_size": file_size,
                    "mime_type": mime_type,
                    "width": img.width,
                    "height": img.height,
                    "format": img.format
                }
            except Exception as e:
                raise ValueError(f"Invalid image file: {str(e)}")
        
        return {
            "valid": True,
            "file_size": file_size,
            "mime_type": mime_type
        }
    
    async def upload_file(
        self,
        file: BinaryIO,
        filename: str,
        tenant_id: str,
        file_type: str
    ) -> dict:
        """Upload file with validation and quota check"""
        # Validate file
        validation = self.validate_file(file, filename, file_type)
        
        # Check quota
        tenant_tier = await self._get_tenant_tier(tenant_id)
        quota_check = await self.check_quota(tenant_id, tenant_tier)
        
        if not quota_check["has_space"]:
            raise ValueError("Storage quota exceeded")
        
        # Generate unique filename
        file_hash = hashlib.md5(file.read()).hexdigest()
        file.seek(0)
        ext = Path(filename).suffix
        unique_filename = f"{tenant_id}/{file_type}/{file_hash}{ext}"
        
        # Upload based on backend
        if self.storage_backend in ["s3", "minio"]:
            try:
                self.s3_client.upload_fileobj(
                    file,
                    self.bucket_name,
                    unique_filename,
                    ExtraArgs={'ContentType': validation['mime_type']}
                )
                file_url = f"https://{self.bucket_name}.s3.amazonaws.com/{unique_filename}"
            except ClientError as e:
                logger.error("s3_upload_failed", error=str(e))
                raise
        else:
            # Local storage
            file_path = self.local_storage_path / unique_filename
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(file_path, 'wb') as f:
                f.write(file.read())
            
            file_url = f"/media/{unique_filename}"
        
        # Save to database
        from app.core.database import get_db_session
        from app.models.media import Media
        
        with get_db_session() as db:
            media = Media(
                tenant_id=tenant_id,
                filename=filename,
                file_path=unique_filename,
                file_url=file_url,
                file_size=validation['file_size'],
                file_type=file_type,
                mime_type=validation['mime_type']
            )
            db.add(media)
            db.commit()
            
            # Track storage usage
            track_storage_usage(tenant_id, file_type, validation['file_size'])
            
            return {
                "id": media.id,
                "url": file_url,
                "size": validation['file_size'],
                "type": file_type
            }
    
    async def cleanup_orphaned_files(self):
        """Remove files not referenced in database"""
        from app.core.database import get_db_session
        from app.models.media import Media
        
        with get_db_session() as db:
            # Get all file paths from database
            db_files = set(row[0] for row in db.query(Media.file_path).all())
        
        if self.storage_backend == "local":
            # List all files in storage
            all_files = []
            for root, dirs, files in os.walk(self.local_storage_path):
                for file in files:
                    rel_path = Path(root).relative_to(self.local_storage_path) / file
                    all_files.append(str(rel_path))
            
            # Find orphaned files
            orphaned = set(all_files) - db_files
            
            # Delete orphaned files
            for orphan in orphaned:
                file_path = self.local_storage_path / orphan
                if file_path.exists():
                    file_path.unlink()
                    logger.info("orphaned_file_deleted", file=str(orphan))
            
            return len(orphaned)
        
        return 0
    
    async def _get_tenant_tier(self, tenant_id: str) -> str:
        """Get tenant subscription tier"""
        from app.core.database import get_db_session
        from app.models.tenant import Tenant
        
        with get_db_session() as db:
            tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
            return tenant.subscription_tier if tenant else "free"
