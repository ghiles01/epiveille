"""previsions

Revision ID: 1badbdeb2f17
Revises: 42de3644cad8
Create Date: 2026-12-21 12:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1badbdeb2f17'
down_revision: Union[str, Sequence[str], None] = '42de3644cad8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('forecasts',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('model_key', sa.String(length=60), nullable=False),
    sa.Column('as_of', sa.Date(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('region_code', sa.String(length=3), nullable=False),
    sa.Column('age_group', sa.String(length=8), nullable=False),
    sa.Column('week', sa.String(length=8), nullable=False),
    sa.Column('horizon', sa.Integer(), nullable=False),
    sa.Column('target_week', sa.String(length=8), nullable=False),
    sa.Column('q10', sa.Float(), nullable=False),
    sa.Column('q50', sa.Float(), nullable=False),
    sa.Column('q90', sa.Float(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('model_key', 'week', 'region_code', 'age_group', 'horizon', name='uq_forecast'),
    schema='ml'
    )
    op.create_index('ix_forecasts_lookup', 'forecasts', ['region_code', 'target_week'], unique=False, schema='ml')


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_forecasts_lookup', table_name='forecasts', schema='ml')
    op.drop_table('forecasts', schema='ml')
