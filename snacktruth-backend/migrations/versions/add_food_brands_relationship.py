"""add food_brands many-to-many relationship

Revision ID: add_food_brands_rel
Revises: f3981490113d
Create Date: 2025-11-10 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_food_brands_rel'
down_revision = 'f3981490113d'
branch_labels = None
depends_on = None


def upgrade():
    # Create food_brands association table
    op.create_table('food_brands',
        sa.Column('food_id', sa.Integer(), nullable=False),
        sa.Column('brand_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['brand_id'], ['brands.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['food_id'], ['foods.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('food_id', 'brand_id')
    )


def downgrade():
    # Drop food_brands association table
    op.drop_table('food_brands')
