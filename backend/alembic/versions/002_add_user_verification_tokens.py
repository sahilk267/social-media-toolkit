"""Add verification and reset tokens to users table

Revision ID: 002_add_user_verification_tokens
Revises: 001_enable_rls
Create Date: 2025-01-26 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '002_add_user_verification_tokens'
down_revision = '001_enable_rls'
branch_labels = None
depends_on = None


def upgrade():
    """Add verification_token, reset_token, and reset_token_expires columns to users table"""
    
    # Add verification_token column
    op.add_column('users', sa.Column('verification_token', sa.String(255), nullable=True))
    
    # Add reset_token column
    op.add_column('users', sa.Column('reset_token', sa.String(255), nullable=True))
    
    # Add reset_token_expires column
    op.add_column('users', sa.Column('reset_token_expires', sa.DateTime(), nullable=True))
    
    # Create index on verification_token for faster lookups
    op.create_index('ix_users_verification_token', 'users', ['verification_token'], unique=False)


def downgrade():
    """Remove verification and reset token columns"""
    
    # Drop index
    op.drop_index('ix_users_verification_token', table_name='users')
    
    # Drop columns
    op.drop_column('users', 'reset_token_expires')
    op.drop_column('users', 'reset_token')
    op.drop_column('users', 'verification_token')

