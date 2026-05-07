"""Add youtube_video_id to foods, harmful_ingredients, and ingredients

Revision ID: add_youtube_video_id
Revises: 907827131e7d
Create Date: 2025-11-13 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_youtube_video_id'
down_revision = 'cecb87e6c828'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)
    
    # Add youtube_video_id to foods table
    foods_cols = {c['name'] for c in insp.get_columns('foods')}
    with op.batch_alter_table('foods', schema=None) as batch_op:
        if 'youtube_video_id' not in foods_cols:
            batch_op.add_column(sa.Column('youtube_video_id', sa.String(length=128), nullable=True))
    
    # Add youtube_video_id to harmful_ingredients table
    harmful_cols = {c['name'] for c in insp.get_columns('harmful_ingredients')}
    with op.batch_alter_table('harmful_ingredients', schema=None) as batch_op:
        if 'youtube_video_id' not in harmful_cols:
            batch_op.add_column(sa.Column('youtube_video_id', sa.String(length=128), nullable=True))
    
    # Add youtube_video_id to ingredients table
    ingredients_cols = {c['name'] for c in insp.get_columns('ingredients')}
    with op.batch_alter_table('ingredients', schema=None) as batch_op:
        if 'youtube_video_id' not in ingredients_cols:
            batch_op.add_column(sa.Column('youtube_video_id', sa.String(length=128), nullable=True))


def downgrade():
    with op.batch_alter_table('foods', schema=None) as batch_op:
        batch_op.drop_column('youtube_video_id')
    
    with op.batch_alter_table('harmful_ingredients', schema=None) as batch_op:
        batch_op.drop_column('youtube_video_id')
    
    with op.batch_alter_table('ingredients', schema=None) as batch_op:
        batch_op.drop_column('youtube_video_id')

