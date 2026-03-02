"""Quick test to verify all imports work"""
import sys

def test_imports():
    """Test that all critical modules can be imported"""
    try:
        from app.main import app
        print("✅ app.main imported successfully")
        
        from app.core.config import settings
        print("✅ app.core.config imported successfully")
        
        from app.core.database import engine, get_db
        print("✅ app.core.database imported successfully")
        
        from app.core.security import verify_password, get_password_hash
        print("✅ app.core.security imported successfully")
        
        from app.services.auth_service import AuthService
        print("✅ app.services.auth_service imported successfully")
        
        from app.api.v1.auth import router
        print("✅ app.api.v1.auth imported successfully")
        
        from app.schemas.auth import UserRegister, UserLogin, TokenResponse
        print("✅ app.schemas.auth imported successfully")
        
        from app.models.user import User
        from app.models.tenant import Tenant
        print("✅ app.models imported successfully")
        
        print("\n🎉 All imports successful! Authentication system is ready.")
        return True
        
    except Exception as e:
        print(f"❌ Import error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)

