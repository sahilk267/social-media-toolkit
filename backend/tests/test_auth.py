"""Tests for authentication endpoints"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.models.user import User
from app.models.tenant import Tenant
from app.core.security import get_password_hash
from app.core.multi_tenant import TenantContext

client = TestClient(app)


@pytest.fixture
def test_tenant(db: Session) -> Tenant:
    """Create a test tenant"""
    tenant = Tenant(
        name="Test Tenant",
        slug="test-tenant",
        subscription_tier="free",
        subscription_status="active"
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


@pytest.fixture
def test_user(db: Session, test_tenant: Tenant) -> User:
    """Create a test user"""
    user = User(
        email="test@example.com",
        hashed_password=get_password_hash("TestPassword123"),
        full_name="Test User",
        tenant_id=test_tenant.id,
        is_active=True,
        is_verified=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_register_user_success(db: Session, test_tenant: Tenant):
    """Test successful user registration"""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "password": "NewPassword123",
            "full_name": "New User",
            "tenant_name": None
        }
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["full_name"] == "New User"
    assert "id" in data
    assert "tenant_id" in data


def test_register_user_with_tenant(db: Session):
    """Test user registration with new tenant creation"""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "tenantowner@example.com",
            "password": "Password123",
            "full_name": "Tenant Owner",
            "tenant_name": "My New Company"
        }
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "tenantowner@example.com"
    assert "tenant_id" in data


def test_register_duplicate_email(db: Session, test_user: User):
    """Test registration with duplicate email fails"""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": test_user.email,
            "password": "Password123",
            "full_name": "Duplicate User"
        }
    )
    
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"].lower()


def test_register_weak_password(db: Session):
    """Test registration with weak password fails"""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "weakpass@example.com",
            "password": "123",  # Too short
            "full_name": "Weak Password User"
        }
    )
    
    assert response.status_code == 422  # Validation error


def test_login_success(db: Session, test_user: User):
    """Test successful login"""
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user.email,
            "password": "TestPassword123"
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert "expires_in" in data


def test_login_wrong_password(db: Session, test_user: User):
    """Test login with wrong password fails"""
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user.email,
            "password": "WrongPassword123"
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    assert response.status_code == 401
    assert "incorrect" in response.json()["detail"].lower()


def test_login_nonexistent_user(db: Session):
    """Test login with nonexistent user fails"""
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "nonexistent@example.com",
            "password": "Password123"
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    assert response.status_code == 401


def test_get_current_user(db: Session, test_user: User):
    """Test getting current user info with valid token"""
    # First login to get token
    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user.email,
            "password": "TestPassword123"
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    token = login_response.json()["access_token"]
    
    # Get current user
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == test_user.email
    assert data["full_name"] == test_user.full_name
    assert data["id"] == str(test_user.id)


def test_get_current_user_invalid_token(db: Session):
    """Test getting current user with invalid token fails"""
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid_token_here"}
    )
    
    assert response.status_code == 401


def test_refresh_token(db: Session, test_user: User):
    """Test token refresh"""
    # First login to get tokens
    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user.email,
            "password": "TestPassword123"
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    refresh_token = login_response.json()["refresh_token"]
    
    # Refresh token
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["access_token"] != login_response.json()["access_token"]  # New token


def test_refresh_token_invalid(db: Session):
    """Test refresh with invalid token fails"""
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "invalid_refresh_token"}
    )
    
    assert response.status_code == 401


def test_tenant_isolation_on_login(db: Session):
    """Test that users from different tenants cannot access each other's data"""
    # Create two tenants
    tenant1 = Tenant(
        name="Tenant 1",
        slug="tenant-1",
        subscription_tier="free",
        subscription_status="active"
    )
    tenant2 = Tenant(
        name="Tenant 2",
        slug="tenant-2",
        subscription_tier="free",
        subscription_status="active"
    )
    db.add_all([tenant1, tenant2])
    db.commit()
    
    # Create users in each tenant
    user1 = User(
        email="user1@tenant1.com",
        hashed_password=get_password_hash("Password123"),
        full_name="User 1",
        tenant_id=tenant1.id,
        is_active=True,
        is_verified=True
    )
    user2 = User(
        email="user2@tenant2.com",
        hashed_password=get_password_hash("Password123"),
        full_name="User 2",
        tenant_id=tenant2.id,
        is_active=True,
        is_verified=True
    )
    db.add_all([user1, user2])
    db.commit()
    
    # Login as user1
    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": user1.email,
            "password": "Password123"
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    token = login_response.json()["access_token"]
    
    # Get current user - should only see user1's data
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == user1.email
    assert data["tenant_id"] == str(tenant1.id)

