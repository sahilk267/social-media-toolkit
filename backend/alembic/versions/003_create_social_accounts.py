"""Create social_accounts table

Revision ID: 003_create_social_accounts
Revises: 002_add_user_verification_tokens
Create Date: 2025-01-26 15:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '003_create_social_accounts'
down_revision = '002_add_user_verification_tokens'
branch_labels = None
depends_on = None


def upgrade():
	"""Create social_accounts table"""
	
	op.create_table(
		'social_accounts',
		sa.Column('id', sa.String(), nullable=False),
		sa.Column('tenant_id', sa.String(), nullable=False),
		sa.Column('platform', sa.String(50), nullable=False),
		sa.Column('account_id', sa.String(255), nullable=False),
		sa.Column('account_name', sa.String(255), nullable=False),
		sa.Column('access_token_encrypted', sa.Text(), nullable=False),
		sa.Column('refresh_token_encrypted', sa.Text(), nullable=True),
		sa.Column('token_expires_at', sa.DateTime(), nullable=True),
		sa.Column('last_token_refresh', sa.DateTime(), nullable=True),
		sa.Column('metadata', postgresql.JSON(astext_type=sa.Text()), nullable=True),
		sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
		sa.Column('is_verified', sa.Boolean(), nullable=False, server_default='false'),
		sa.Column('oauth_state', sa.String(255), nullable=True),
		sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
		sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
		sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
		sa.PrimaryKeyConstraint('id')
	)
	
	# Create indexes
	op.create_index('ix_social_accounts_tenant_id', 'social_accounts', ['tenant_id'])
	op.create_index('ix_social_accounts_platform', 'social_accounts', ['platform'])
	op.create_index('ix_social_accounts_is_active', 'social_accounts', ['is_active'])
	op.create_index('ix_social_accounts_tenant_platform', 'social_accounts', ['tenant_id', 'platform'])
	
	# Enable RLS (Row Level Security)
	op.execute("ALTER TABLE social_accounts ENABLE ROW LEVEL SECURITY")
	
	# Create RLS policy: tenants can only see their own accounts
	op.execute("""
		CREATE POLICY social_accounts_tenant_isolation ON social_accounts
		FOR ALL
		USING (tenant_id = current_setting('app.current_tenant_id', true))
		WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true))
	""")


def downgrade():
	"""Drop social_accounts table"""
	
	# Drop RLS policy
	op.execute("DROP POLICY IF EXISTS social_accounts_tenant_isolation ON social_accounts")
	
	# Drop indexes
	op.drop_index('ix_social_accounts_tenant_platform', table_name='social_accounts')
	op.drop_index('ix_social_accounts_is_active', table_name='social_accounts')
	op.drop_index('ix_social_accounts_platform', table_name='social_accounts')
	op.drop_index('ix_social_accounts_tenant_id', table_name='social_accounts')
	
	# Drop table
	op.drop_table('social_accounts')

