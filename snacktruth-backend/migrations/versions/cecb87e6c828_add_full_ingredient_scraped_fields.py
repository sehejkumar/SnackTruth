"""add full ingredient scraped fields

Revision ID: cecb87e6c828
Revises: 6a862a29cde9
Create Date: 2025-11-11 21:48:07.930660

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'cecb87e6c828'
down_revision: Union[str, Sequence[str], None] = '6a862a29cde9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("ingredients", schema=None) as batch_op:
        batch_op.add_column(sa.Column("why_harmful", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("use_case", sa.String(length=256), nullable=True))
        batch_op.add_column(sa.Column("overconsumption", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("where_produced", sa.String(length=256), nullable=True))
        batch_op.add_column(sa.Column("alternatives", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("media", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("specific_foods", sa.JSON(), nullable=True))
        # Use brands_json to avoid clashing with the existing relationship Ingredient.brands
        batch_op.add_column(sa.Column("brands_json", sa.JSON(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("ingredients", schema=None) as batch_op:
        batch_op.drop_column("brands_json")
        batch_op.drop_column("specific_foods")
        batch_op.drop_column("media")
        batch_op.drop_column("alternatives")
        batch_op.drop_column("where_produced")
        batch_op.drop_column("overconsumption")
        batch_op.drop_column("use_case")
        batch_op.drop_column("why_harmful")
