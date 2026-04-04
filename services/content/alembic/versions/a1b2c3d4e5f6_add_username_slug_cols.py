"""add author_username and community_slug columns

Revision ID: a1b2c3d4e5f6
Revises: 15d322173f64
Create Date: 2026-04-10 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '15d322173f64'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('posts', sa.Column('author_username', sa.String(length=150), nullable=False, server_default=''))
    op.add_column('posts', sa.Column('community_slug', sa.String(length=150), nullable=False, server_default=''))
    op.add_column('comments', sa.Column('author_username', sa.String(length=150), nullable=False, server_default=''))


def downgrade() -> None:
    op.drop_column('comments', 'author_username')
    op.drop_column('posts', 'community_slug')
    op.drop_column('posts', 'author_username')
