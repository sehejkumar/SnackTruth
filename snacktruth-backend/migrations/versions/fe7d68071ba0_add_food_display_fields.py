"""extend harmful_ingredients rich fields

Revision ID: fe7d68071ba0
Revises: f1ab322b1a16
Create Date: 2025-10-21 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fe7d68071ba0'
down_revision = 'c742c9ce16d6'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)
    cols = {c['name'] for c in insp.get_columns('harmful_ingredients')}

    with op.batch_alter_table('harmful_ingredients', schema=None) as batch_op:
        if 'why_harmful' not in cols:
            batch_op.add_column(sa.Column('why_harmful', sa.Text(), nullable=True))
        if 'use_case' not in cols:
            batch_op.add_column(sa.Column('use_case', sa.String(length=256), nullable=True))
        if 'overconsumption' not in cols:
            batch_op.add_column(sa.Column('overconsumption', sa.Text(), nullable=True))
        if 'where_produced' not in cols:
            batch_op.add_column(sa.Column('where_produced', sa.String(length=256), nullable=True))
        if 'alternatives' not in cols:
            batch_op.add_column(sa.Column('alternatives', sa.JSON(), nullable=True))
        if 'media' not in cols:
            batch_op.add_column(sa.Column('media', sa.JSON(), nullable=True))
        if 'specific_foods' not in cols:
            batch_op.add_column(sa.Column('specific_foods', sa.JSON(), nullable=True))
        if 'brands' not in cols:
            batch_op.add_column(sa.Column('brands', sa.JSON(), nullable=True))


def downgrade():
    with op.batch_alter_table('harmful_ingredients', schema=None) as batch_op:
        for name in [
            'brands',
            'specific_foods',
            'media',
            'alternatives',
            'where_produced',
            'overconsumption',
            'use_case',
            'why_harmful',
        ]:
            batch_op.drop_column(name)