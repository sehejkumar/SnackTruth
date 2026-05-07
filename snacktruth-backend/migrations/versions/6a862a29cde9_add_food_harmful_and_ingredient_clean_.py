"""add food harmful and ingredient clean name

Revision ID: 6a862a29cde9
Revises: 907827131e7d
Create Date: 2025-11-11 21:28:29.611475

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6a862a29cde9'
down_revision: Union[str, Sequence[str], None] = '907827131e7d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("foods", schema=None) as batch_op:
        batch_op.add_column(sa.Column("harmful_ingredients", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("brand_name", sa.String(length=255), nullable=True))

    with op.batch_alter_table("ingredients", schema=None) as batch_op:
        batch_op.add_column(sa.Column("clean_name", sa.String(length=255), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("ingredients", schema=None) as batch_op:
        batch_op.drop_column("clean_name")

    with op.batch_alter_table("foods", schema=None) as batch_op:
        batch_op.drop_column("brand_name")
        batch_op.drop_column("harmful_ingredients")
