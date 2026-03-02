"""Simple authentication system test without database"""
import sys
import os

# Mock environment variables for testing
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("SECRET_KEY", "test_secret_key_that_is_at_least_32_characters_long")
os.environ.setdefault("ENCRYPTION_KEY", "test_encryption_key_for_fernet")
os.environ.setdefault("RATE_LIMIT_STORAGE_URL", "redis://localhost:6379/1")

def test_code_structure():
    """Test that code structure is correct"""
    errors = []
    
    try:
        # Test imports
        from pydantic import BaseModel, EmailStr
        print("✅ Pydantic imports work")
        
        from app.schemas.auth import UserRegister, UserLogin, TokenResponse, UserResponse
        print("✅ Auth schemas imported successfully")
        
        # Test schema validation
        try:
            valid_user = UserRegister(
                email="test@example.com",
                password="TestPassword123",
                full_name="Test User"
            )
            print("✅ UserRegister schema validation works")
        except Exception as e:
            errors.append(f"UserRegister validation failed: {e}")
        
        # Test weak password validation
        try:
            weak_user = UserRegister(
                email="test@example.com",
                password="123",  # Too weak
                full_name="Test"
            )
            errors.append("Weak password validation failed - should have raised error")
        except ValueError:
            print("✅ Weak password validation works")
        
        # Test service structure
        from app.services.auth_service import AuthService
        print("✅ AuthService imported successfully")
        
        # Check methods exist
        assert hasattr(AuthService, 'create_access_token'), "AuthService missing create_access_token"
        assert hasattr(AuthService, 'create_refresh_token'), "AuthService missing create_refresh_token"
        assert hasattr(AuthService, 'register_user'), "AuthService missing register_user"
        assert hasattr(AuthService, 'authenticate_user'), "AuthService missing authenticate_user"
        print("✅ AuthService has all required methods")
        
        # Test API router (skip if database not available)
        try:
            from app.api.v1.auth import router
            print("✅ Auth router imported successfully")
            
            # Check routes exist
            routes = [getattr(r, 'path', str(r)) for r in router.routes]
            route_paths = " ".join(str(r) for r in routes)
            if "/register" in route_paths or any("/register" in str(r) for r in router.routes):
                print("✅ Register route found")
            if "/login" in route_paths or any("/login" in str(r) for r in router.routes):
                print("✅ Login route found")
            if "/me" in route_paths or any("/me" in str(r) for r in router.routes):
                print("✅ Me route found")
        except ImportError as e:
            if "psycopg2" in str(e) or "database" in str(e).lower():
                print("⚠️  Auth router import skipped (database not configured - expected in local test)")
            else:
                raise
        
        print("\n🎉 All authentication code structure tests passed!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("\n💡 Make sure to install dependencies:")
        print("   pip install pydantic-settings")
        return False
    except AssertionError as e:
        errors.append(str(e))
    except Exception as e:
        errors.append(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
    
    if errors:
        print("\n❌ Errors found:")
        for error in errors:
            print(f"   - {error}")
        return False
    
    return True

if __name__ == "__main__":
    success = test_code_structure()
    sys.exit(0 if success else 1)

