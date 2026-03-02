from typing import Dict, Any, List
from pydantic import BaseModel, validator
import logging

logger = logging.getLogger(__name__)

class PlatformSpecs:
    """Social media platform specifications and validators"""
    
    SPECIFICATIONS = {
        "instagram": {
            "post": {
                "caption_max_length": 2200,
                "hashtags_max": 30,
                "hashtags_recommended": 11,
                "mentions_max": 20,
                "image_formats": ["jpg", "jpeg", "png"],
                "image_min_resolution": (320, 320),
                "image_max_resolution": (1080, 1350),
                "image_aspect_ratios": ["1:1", "4:5", "1.91:1"],
                "video_max_duration": 60,
                "video_min_duration": 3,
                "video_max_size_mb": 100,
                "video_formats": ["mp4", "mov"],
                "posts_per_day_limit": 25,
                "api_rate_limit_hour": 200
            },
            "story": {
                "duration_seconds": 15,
                "aspect_ratio": "9:16",
                "resolution": (1080, 1920),
                "video_max_size_mb": 4
            },
            "reel": {
                "max_duration": 90,
                "min_duration": 3,
                "aspect_ratio": "9:16",
                "video_max_size_mb": 4
            }
        },
        "facebook": {
            "post": {
                "text_max_length": 63206,
                "image_max_size_mb": 4,
                "video_max_size_gb": 10,
                "video_max_duration_minutes": 240,
                "posts_per_day_limit": None,
                "api_rate_limit_hour": 200
            }
        },
        "twitter": {
            "tweet": {
                "text_max_length": 280,
                "media_max_count": 4,
                "image_max_size_mb": 5,
                "gif_max_size_mb": 15,
                "video_max_size_mb": 512,
                "video_max_duration": 140,
                "hashtags_recommended": 2,
                "api_rate_limit_3hours": 300
            }
        },
        "linkedin": {
            "post": {
                "text_max_length": 3000,
                "hashtags_max": 3,
                "image_max_size_mb": 5,
                "video_max_size_mb": 200,
                "video_max_duration": 600,
                "posts_per_day_limit_person": 100,
                "posts_per_day_limit_company": 150
            }
        },
        "youtube": {
            "video": {
                "title_max_length": 100,
                "description_max_length": 5000,
                "tags_max_chars": 500,
                "video_max_size_gb": 256,
                "video_max_duration_hours": 12,
                "daily_upload_limit": 10
            }
        },
        "pinterest": {
            "pin": {
                "title_max_length": 100,
                "description_max_length": 500,
                "image_max_size_mb": 32,
                "video_max_size_gb": 2,
                "video_max_duration": 900,
                "aspect_ratio_recommended": "2:3"
            }
        },
        "tiktok": {
            "video": {
                "caption_max_length": 2200,
                "hashtags_max": 30,
                "video_max_duration": 180,
                "video_max_size_mb": 287.6,
                "aspect_ratio": "9:16",
                "posts_per_day_limit": None
            }
        }
    }
    
    @classmethod
    def validate_content(cls, platform: str, content_type: str, content: Dict[str, Any]) -> Dict[str, Any]:
        """Validate content against platform specifications"""
        if platform not in cls.SPECIFICATIONS:
            raise ValueError(f"Platform {platform} not supported")
        
        if content_type not in cls.SPECIFICATIONS[platform]:
            raise ValueError(f"Content type {content_type} not supported for {platform}")
        
        specs = cls.SPECIFICATIONS[platform][content_type]
        errors = []
        warnings = []
        
        # Validate text length
        if "text" in content:
            text_len = len(content["text"])
            max_len = specs.get("text_max_length") or specs.get("caption_max_length")
            
            if max_len and text_len > max_len:
                errors.append(f"Text length {text_len} exceeds max {max_len}")
        
        # Validate hashtags
        if "hashtags" in content:
            hashtag_count = len(content["hashtags"])
            max_hashtags = specs.get("hashtags_max")
            
            if max_hashtags and hashtag_count > max_hashtags:
                errors.append(f"Hashtag count {hashtag_count} exceeds max {max_hashtags}")
        
        # Validate media
        if "media" in content:
            for media_item in content["media"]:
                media_type = media_item.get("type")
                file_size_mb = media_item.get("size_mb")
                
                if media_type == "image":
                    max_size = specs.get("image_max_size_mb")
                    if max_size and file_size_mb > max_size:
                        errors.append(f"Image size {file_size_mb}MB exceeds max {max_size}MB")
                
                elif media_type == "video":
                    max_size_mb = specs.get("video_max_size_mb")
                    max_size_gb = specs.get("video_max_size_gb")
                    max_size = max_size_mb or (max_size_gb * 1024 if max_size_gb else None)
                    
                    if max_size and file_size_mb > max_size:
                        errors.append(f"Video size {file_size_mb}MB exceeds max {max_size}MB")
                    
                    duration = media_item.get("duration_seconds")
                    max_duration = specs.get("video_max_duration")
                    
                    if max_duration and duration > max_duration:
                        errors.append(f"Video duration {duration}s exceeds max {max_duration}s")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "specs": specs
        }
    
    @classmethod
    def auto_format_content(cls, platform: str, content_type: str, content: Dict[str, Any]) -> Dict[str, Any]:
        """Auto-format content to fit platform requirements"""
        specs = cls.SPECIFICATIONS[platform][content_type]
        formatted = content.copy()
        
        # Truncate text if needed
        if "text" in formatted:
            max_len = specs.get("text_max_length") or specs.get("caption_max_length")
            if max_len and len(formatted["text"]) > max_len:
                formatted["text"] = formatted["text"][:max_len-3] + "..."
        
        # Limit hashtags
        if "hashtags" in formatted:
            max_hashtags = specs.get("hashtags_max")
            if max_hashtags:
                formatted["hashtags"] = formatted["hashtags"][:max_hashtags]
        
        return formatted
    
    @classmethod
    def get_platform_limits(cls, platform: str) -> Dict[str, Any]:
        """Get all limits for a platform"""
        return cls.SPECIFICATIONS.get(platform, {})
    
    @classmethod
    def get_supported_platforms(cls) -> List[str]:
        """Get list of supported platforms"""
        return list(cls.SPECIFICATIONS.keys())
    
    @classmethod
    def get_content_types(cls, platform: str) -> List[str]:
        """Get supported content types for a platform"""
        return list(cls.SPECIFICATIONS.get(platform, {}).keys())
    
    @classmethod
    def validate_image_dimensions(cls, platform: str, content_type: str, width: int, height: int) -> bool:
        """Validate image dimensions for platform"""
        specs = cls.SPECIFICATIONS.get(platform, {}).get(content_type, {})
        
        min_res = specs.get("image_min_resolution")
        max_res = specs.get("image_max_resolution")
        
        if min_res and (width < min_res[0] or height < min_res[1]):
            return False
        
        if max_res and (width > max_res[0] or height > max_res[1]):
            return False
        
        return True
    
    @classmethod
    def get_optimal_image_size(cls, platform: str, content_type: str) -> tuple:
        """Get optimal image size for platform"""
        specs = cls.SPECIFICATIONS.get(platform, {}).get(content_type, {})
        
        # Return max resolution as optimal
        max_res = specs.get("image_max_resolution")
        if max_res:
            return max_res
        
        # Default sizes
        defaults = {
            "instagram": (1080, 1080),
            "facebook": (1200, 630),
            "twitter": (1200, 675),
            "linkedin": (1200, 627),
            "pinterest": (1000, 1500),
        }
        
        return defaults.get(platform, (1080, 1080))
