import pytest
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import engine, SessionLocal
from app.core.multi_tenant import TenantContext, TenantIsolationError
from app.models.tenant import Tenant
from app.models.user import User
from app.models.post import Post

class TestTenantIsolation:
    """Comprehensive tenant isolation security tests"""
    
    def test_cross_tenant_data_access_blocked(self):
        """Verify Tenant A cannot access Tenant B's data"""
        # Create data for Tenant A
        db = SessionLocal()
        TenantContext.set_tenant(db, "tenant_a")
        
        tenant_a = Tenant(
            id="tenant_a",
            name="Tenant A",
            slug="tenant-a",
            tenant_id="tenant_a"
        )
        db.add(tenant_a)
        
        user_a = User(
            email="user_a@example.com",
            hashed_password="hashed_password",
            full_name="User A",
            tenant_id="tenant_a"
        )
        db.add(user_a)
        
        post_a = Post(
            title="Tenant A Post",
            content="Secret content",
            platforms=["instagram"],
            tenant_id="tenant_a",
            user_id=user_a.id
        )
        db.add(post_a)
        db.commit()
        
        # Switch to Tenant B
        TenantContext.set_tenant(db, "tenant_b")
        
        # Tenant B should see zero posts
        posts = db.query(Post).all()
        assert len(posts) == 0
        
        # Tenant B should see zero users
        users = db.query(User).all()
        assert len(users) == 0
        
        # Tenant B should see zero tenants
        tenants = db.query(Tenant).all()
        assert len(tenants) == 0
        
        db.close()
    
    def test_join_query_tenant_isolation(self):
        """Verify JOIN queries respect RLS on all tables"""
        db = SessionLocal()
        TenantContext.set_tenant(db, "tenant_a")
        
        # Create test data
        tenant_a = Tenant(
            id="tenant_a",
            name="Tenant A",
            slug="tenant-a",
            tenant_id="tenant_a"
        )
        db.add(tenant_a)
        
        user_a = User(
            email="user_a@example.com",
            hashed_password="hashed_password",
            full_name="User A",
            tenant_id="tenant_a"
        )
        db.add(user_a)
        
        post_a = Post(
            title="Test Post",
            content="Test content",
            platforms=["instagram"],
            tenant_id="tenant_a",
            user_id=user_a.id
        )
        db.add(post_a)
        db.commit()
        
        # Query with JOIN
        results = db.query(Post).join(User).all()
        
        # All results must belong to tenant_a
        for post in results:
            assert post.tenant_id == "tenant_a"
            assert post.user.tenant_id == "tenant_a"
        
        db.close()
    
    def test_connection_pool_context_leak(self):
        """Verify tenant context doesn't leak between requests"""
        # Set Tenant A context
        db = SessionLocal()
        TenantContext.set_tenant(db, "tenant_a")
        
        # Create test data
        tenant_a = Tenant(
            id="tenant_a",
            name="Tenant A",
            slug="tenant-a",
            tenant_id="tenant_a"
        )
        db.add(tenant_a)
        db.commit()
        
        posts_a = db.query(Post).all()
        db.close()
        
        # Open new session (simulates connection pool)
        db = SessionLocal()
        
        # Context should be cleared - query should fail or return empty
        with pytest.raises(Exception):
            db.query(Post).all()  # No tenant context set
        
        db.close()
    
    def test_sql_injection_rls_bypass(self):
        """Verify SQL injection cannot bypass RLS"""
        db = SessionLocal()
        TenantContext.set_tenant(db, "tenant_a")
        
        # Attempt SQL injection
        malicious_input = "'; DROP TABLE users; --"
        
        # Should be safely handled by parameterized queries
        results = db.query(Post).filter(Post.title == malicious_input).all()
        assert len(results) == 0
        
        db.close()
    
    def test_superadmin_bypass(self):
        """Verify superadmin can access all tenants (controlled)"""
        db = SessionLocal()
        
        # Create data for multiple tenants
        for tenant_id in ["tenant_a", "tenant_b"]:
            tenant = Tenant(
                id=tenant_id,
                name=f"Tenant {tenant_id}",
                slug=f"tenant-{tenant_id}",
                tenant_id=tenant_id
            )
            db.add(tenant)
            
            user = User(
                email=f"user_{tenant_id}@example.com",
                hashed_password="hashed_password",
                full_name=f"User {tenant_id}",
                tenant_id=tenant_id
            )
            db.add(user)
        db.commit()
        
        # Set superadmin context
        TenantContext.set_tenant(db, "system", is_superadmin=True)
        
        all_tenants = db.query(Tenant).all()
        all_users = db.query(User).all()
        
        # Superadmin should see data from all tenants
        tenant_ids = {tenant.tenant_id for tenant in all_tenants}
        assert len(tenant_ids) == 2  # Both tenants visible
        assert "tenant_a" in tenant_ids
        assert "tenant_b" in tenant_ids
        
        user_tenant_ids = {user.tenant_id for user in all_users}
        assert len(user_tenant_ids) == 2  # Both tenants visible
        
        db.close()
    
    def test_tenant_context_management(self):
        """Test tenant context management functions"""
        db = SessionLocal()
        
        # Test setting tenant context
        TenantContext.set_tenant(db, "test_tenant")
        current_tenant = TenantContext.get_current_tenant(db)
        assert current_tenant == "test_tenant"
        
        # Test superadmin status
        is_superadmin = TenantContext.is_superadmin(db)
        assert is_superadmin == False
        
        # Test setting superadmin context
        TenantContext.set_tenant(db, "system", is_superadmin=True)
        is_superadmin = TenantContext.is_superadmin(db)
        assert is_superadmin == True
        
        # Test clearing context
        TenantContext.clear_tenant(db)
        current_tenant = TenantContext.get_current_tenant(db)
        assert current_tenant is None
        
        db.close()
    
    def test_validate_tenant_access(self):
        """Test tenant access validation"""
        db = SessionLocal()
        
        # Set tenant context
        TenantContext.set_tenant(db, "tenant_a")
        
        # Should allow access to same tenant
        from app.core.multi_tenant import validate_tenant_access
        validate_tenant_access(db, "tenant_a")
        
        # Should deny access to different tenant
        with pytest.raises(TenantIsolationError):
            validate_tenant_access(db, "tenant_b")
        
        # Superadmin should have access to all tenants
        TenantContext.set_tenant(db, "system", is_superadmin=True)
        validate_tenant_access(db, "tenant_a")
        validate_tenant_access(db, "tenant_b")
        
        db.close()
