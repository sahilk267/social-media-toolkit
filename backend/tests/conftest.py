import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import Base
from app.core.multi_tenant import TenantContext
from app.models.tenant import Tenant
from app.models.user import User
from app.models.post import Post

# Test database URL
TEST_DATABASE_URL = "postgresql://test_user:test_password@localhost:5432/test_marketing_platform"

@pytest.fixture(scope="session")
def test_engine():
    """Create test database engine"""
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)

@pytest.fixture(scope="function")
def db_session(test_engine):
    """Create database session for each test"""
    Session = sessionmaker(bind=test_engine)
    session = Session()
    yield session
    session.rollback()
    session.close()

@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)

@pytest.fixture
def test_tenant(db_session):
    """Create test tenant"""
    tenant = Tenant(
        name="Test Agency",
        slug="test-agency",
        subscription_tier="free",
        subscription_status="active"
    )
    db_session.add(tenant)
    db_session.commit()
    db_session.refresh(tenant)
    return tenant

@pytest.fixture
def test_user(db_session, test_tenant):
    """Create test user"""
    user = User(
        email="test@example.com",
        hashed_password="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/8KzqK2a",  # password123
        full_name="Test User",
        tenant_id=test_tenant.id
    )
    db_session.add(user)
    db_session.commit()
    return user

@pytest.fixture
def auth_token(test_user):
    """Generate auth token for test user"""
    from app.core.security import create_access_token
    return create_access_token(
        data={"sub": test_user.email, "tenant_id": test_user.tenant_id}
    )

@pytest.fixture
def auth_headers(auth_token):
    """Generate auth headers"""
    return {"Authorization": f"Bearer {auth_token}"}
