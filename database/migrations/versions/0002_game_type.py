"""Store the IGDB game type label for local catalogue cards."""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("games", sa.Column("game_type", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("games", "game_type")
