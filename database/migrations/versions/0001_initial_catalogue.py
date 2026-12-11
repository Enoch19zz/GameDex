"""initial catalogue

Revision ID: 0001
Revises:
Create Date: 2026-12-11 19:39:14.135362

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'companies',
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('igdb_id', sa.BigInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('igdb_id'),
    )
    op.create_table(
        'games',
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('cover_image_id', sa.String(), nullable=True),
        sa.Column('first_release_date', sa.Date(), nullable=True),
        sa.Column('rating', sa.Float(), nullable=True),
        sa.Column('rating_count', sa.Integer(), nullable=True),
        sa.Column('igdb_updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('igdb_id', sa.BigInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('igdb_id'),
    )
    op.create_index(op.f('ix_games_first_release_date'), 'games', ['first_release_date'], unique=False)
    op.create_table(
        'genres',
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('igdb_id', sa.BigInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('igdb_id'),
    )
    op.create_table(
        'platforms',
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('igdb_id', sa.BigInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('igdb_id'),
    )
    op.create_table(
        'game_companies',
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('developer', sa.Boolean(), nullable=False),
        sa.Column('publisher', sa.Boolean(), nullable=False),
        sa.Column('porting', sa.Boolean(), nullable=False),
        sa.Column('supporting', sa.Boolean(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('company_id', 'game_id'),
    )
    op.create_table(
        'game_genres',
        sa.Column('genre_id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['genre_id'], ['genres.id'], ),
        sa.PrimaryKeyConstraint('genre_id', 'game_id'),
    )
    op.create_index(op.f('ix_game_genres_genre_id'), 'game_genres', ['genre_id'], unique=False)
    op.create_table(
        'game_platforms',
        sa.Column('platform_id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['platform_id'], ['platforms.id'], ),
        sa.PrimaryKeyConstraint('platform_id', 'game_id'),
    )
    op.create_index(op.f('ix_game_platforms_platform_id'), 'game_platforms', ['platform_id'], unique=False)
    op.create_table(
        'release_dates',
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('platform_id', sa.Integer(), nullable=True),
        sa.Column('release_date', sa.Date(), nullable=True),
        sa.Column('date_format', sa.String(), nullable=True),
        sa.Column('label', sa.String(), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('igdb_id', sa.BigInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['platform_id'], ['platforms.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('igdb_id'),
    )
    op.create_index(op.f('ix_release_dates_game_id'), 'release_dates', ['game_id'], unique=False)
    op.create_table(
        'screenshots',
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('image_id', sa.String(), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('igdb_id', sa.BigInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('igdb_id'),
    )
    op.create_index(op.f('ix_screenshots_game_id'), 'screenshots', ['game_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_screenshots_game_id'), table_name='screenshots')
    op.drop_table('screenshots')
    op.drop_index(op.f('ix_release_dates_game_id'), table_name='release_dates')
    op.drop_table('release_dates')
    op.drop_index(op.f('ix_game_platforms_platform_id'), table_name='game_platforms')
    op.drop_table('game_platforms')
    op.drop_index(op.f('ix_game_genres_genre_id'), table_name='game_genres')
    op.drop_table('game_genres')
    op.drop_table('game_companies')
    op.drop_table('platforms')
    op.drop_table('genres')
    op.drop_index(op.f('ix_games_first_release_date'), table_name='games')
    op.drop_table('games')
    op.drop_table('companies')
