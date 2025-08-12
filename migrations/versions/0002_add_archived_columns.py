"""Add archived columns to dzialkowcy and dzialki

Revision ID: 0002_add_archived
Revises: 0001_init
Create Date: 2025-08-12
"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = '0002_add_archived'
down_revision = '0001_init'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('dzialkowcy', sa.Column('archived', sa.Boolean(), nullable=False, server_default=sa.text('0')))
    op.add_column('dzialki', sa.Column('archived', sa.Boolean(), nullable=False, server_default=sa.text('0')))
    # Remove server defaults post backfill for cleanliness
    with op.batch_alter_table('dzialkowcy') as batch:
        batch.alter_column('archived', server_default=None)
    with op.batch_alter_table('dzialki') as batch:
        batch.alter_column('archived', server_default=None)


def downgrade():
    op.drop_column('dzialki', 'archived')
    op.drop_column('dzialkowcy', 'archived')
