"""add food extended fields and fix harmful ingredients

Revision ID: 907827131e7d
Revises: add_food_brands_rel
Create Date: 2025-11-11 16:00:00.488249

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


# revision identifiers, used by Alembic.
revision: str = '907827131e7d'
down_revision: Union[str, Sequence[str], None] = 'add_food_brands_rel'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _get_fk_name(table: str, columns: list[str]) -> str | None:
    bind = op.get_bind()
    inspector = inspect(bind)
    for fk in inspector.get_foreign_keys(table):
        if fk.get("constrained_columns") == columns:
            return fk.get("name")
    return None


def upgrade() -> None:
    """Upgrade schema."""
    fk_name = _get_fk_name("foods", ["brand_id"])

    with op.batch_alter_table("foods", schema=None) as batch_op:
        batch_op.add_column(sa.Column("upc", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("category", sa.String(length=512), nullable=True))
        batch_op.add_column(sa.Column("serving_size", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("food_attributes", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("scores", sa.JSON(), nullable=True))
        if fk_name:
            batch_op.drop_constraint(fk_name, type_="foreignkey")
        batch_op.create_foreign_key(
            "fk_foods_brand_id_brands",
            "brands",
            ["brand_id"],
            ["id"],
            ondelete="SET NULL",
        )

    op.create_index("ix_foods_upc", "foods", ["upc"], unique=False)

    with op.batch_alter_table("harmful_ingredients", schema=None) as batch_op:
        batch_op.add_column(sa.Column("specific_foods", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("brands", sa.JSON(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("harmful_ingredients", schema=None) as batch_op:
        batch_op.drop_column("brands")
        batch_op.drop_column("specific_foods")

    op.drop_index("ix_foods_upc", table_name="foods")

    with op.batch_alter_table("foods", schema=None) as batch_op:
        batch_op.drop_constraint("fk_foods_brand_id_brands", type_="foreignkey")
        batch_op.create_foreign_key(
            "fk_foods_brand_id_brands",
            "brands",
            ["brand_id"],
            ["id"],
        )
        batch_op.drop_column("scores")
        batch_op.drop_column("food_attributes")
        batch_op.drop_column("serving_size")
        batch_op.drop_column("category")
        batch_op.drop_column("upc")
