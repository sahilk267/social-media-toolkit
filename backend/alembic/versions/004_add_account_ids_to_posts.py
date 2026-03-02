"""Add account_ids column to posts table

Revision ID: 004_add_account_ids_to_posts
Revises: 003_create_social_accounts
Create Date: 2025-01-26 16:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '004_add_account_ids_to_posts'
down_revision = '003_create_social_accounts'
branch_labels = None
depends_on = None


def upgrade():
	"""Add account_ids column to posts table"""
	op.add_column('posts', sa.Column('account_ids', postgresql.JSON(astext_type=sa.Text()), nullable=True))


def downgrade():
	"""Remove account_ids column from posts table"""
	op.drop_column('posts', 'account_ids')

