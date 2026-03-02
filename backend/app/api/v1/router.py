from fastapi import APIRouter

# Create main API router
api_router = APIRouter()

# Include sub-routers
from app.api.v1.auth import router as auth_router
from app.api.v1.posts import router as posts_router
from app.api.v1.social import router as social_router

api_router.include_router(auth_router, prefix="/auth", tags=["authentication"])
api_router.include_router(posts_router, prefix="/posts", tags=["posts"])
api_router.include_router(social_router, prefix="/social", tags=["social"])

@api_router.get("/")
async def api_root():
	"""API root endpoint"""
	return {
		"message": "Marketing Agency Platform API v1",
		"version": "1.0.0",
		"endpoints": {
			"auth": "/api/v1/auth",
			"posts": "/api/v1/posts",
			"social": "/api/v1/social",
			"clients": "/api/v1/clients",
			"analytics": "/api/v1/analytics"
		}
	}
