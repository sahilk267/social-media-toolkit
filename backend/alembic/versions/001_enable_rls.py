"""Enable Row-Level Security

Revision ID: 001_enable_rls
Revises: 
Create Date: 2025-01-26 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '001_enable_rls'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    """Enable RLS on all tenant-scoped tables"""
    
    # Enable RLS on all tables
    tables = [
        'tenants', 'users', 'clients', 'websites', 'posts', 
        'templates', 'social_accounts', 'schedules', 'campaigns', 
        'analytics', 'media'
    ]
    
    for table in tables:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    
    # Create RLS policies for tenant isolation
    policies = [
        # Tenants table - users can only see their own tenant
        """
        CREATE POLICY tenant_isolation_policy ON tenants
            USING (id::text = current_setting('app.current_tenant', true));
        """,
        
        # Users table - users can only see users in their tenant
        """
        CREATE POLICY tenant_isolation_policy ON users
            USING (tenant_id::text = current_setting('app.current_tenant', true));
        """,
        
        # Posts table - users can only see posts in their tenant
        """
        CREATE POLICY tenant_isolation_policy ON posts
            USING (tenant_id::text = current_setting('app.current_tenant', true));
        """,
        
        # Clients table - users can only see clients in their tenant
        """
        CREATE POLICY tenant_isolation_policy ON clients
            USING (tenant_id::text = current_setting('app.current_tenant', true));
        """,
        
        # Websites table - users can only see websites in their tenant
        """
        CREATE POLICY tenant_isolation_policy ON websites
            USING (tenant_id::text = current_setting('app.current_tenant', true));
        """,
        
        # Templates table - users can see public templates or their tenant's templates
        """
        CREATE POLICY tenant_isolation_policy ON templates
            USING (
                is_public = true OR 
                tenant_id::text = current_setting('app.current_tenant', true)
            );
        """,
        
        # Social accounts table - users can only see accounts in their tenant
        """
        CREATE POLICY tenant_isolation_policy ON social_accounts
            USING (tenant_id::text = current_setting('app.current_tenant', true));
        """,
        
        # Schedules table - users can only see schedules in their tenant
        """
        CREATE POLICY tenant_isolation_policy ON schedules
            USING (tenant_id::text = current_setting('app.current_tenant', true));
        """,
        
        # Campaigns table - users can only see campaigns in their tenant
        """
        CREATE POLICY tenant_isolation_policy ON campaigns
            USING (tenant_id::text = current_setting('app.current_tenant', true));
        """,
        
        # Analytics table - users can only see analytics in their tenant
        """
        CREATE POLICY tenant_isolation_policy ON analytics
            USING (tenant_id::text = current_setting('app.current_tenant', true));
        """,
        
        # Media table - users can only see media in their tenant
        """
        CREATE POLICY tenant_isolation_policy ON media
            USING (tenant_id::text = current_setting('app.current_tenant', true));
        """,
    ]
    
    for policy in policies:
        op.execute(policy)
    
    # Bypass RLS for superadmin (carefully controlled)
    superadmin_policies = [
        """
        CREATE POLICY superadmin_bypass_policy ON tenants
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
        """
        CREATE POLICY superadmin_bypass_policy ON users
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
        """
        CREATE POLICY superadmin_bypass_policy ON posts
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
        """
        CREATE POLICY superadmin_bypass_policy ON clients
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
        """
        CREATE POLICY superadmin_bypass_policy ON websites
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
        """
        CREATE POLICY superadmin_bypass_policy ON templates
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
        """
        CREATE POLICY superadmin_bypass_policy ON social_accounts
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
        """
        CREATE POLICY superadmin_bypass_policy ON schedules
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
        """
        CREATE POLICY superadmin_bypass_policy ON campaigns
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
        """
        CREATE POLICY superadmin_bypass_policy ON analytics
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
        """
        CREATE POLICY superadmin_bypass_policy ON media
            USING (current_setting('app.is_superadmin', true)::boolean = true);
        """,
    ]
    
    for policy in superadmin_policies:
        op.execute(policy)

def downgrade():
    """Disable RLS on all tables"""
    
    tables = [
        'tenants', 'users', 'clients', 'websites', 'posts', 
        'templates', 'social_accounts', 'schedules', 'campaigns', 
        'analytics', 'media'
    ]
    
    for table in tables:
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
