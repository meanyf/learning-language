"""Store review progress on each word set item."""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("word_set_items", sa.Column("review_interval_days", sa.SmallInteger()))
    op.add_column("word_set_items", sa.Column("next_review_at", sa.DateTime(timezone=True)))
    op.add_column("word_set_items", sa.Column("learned_at", sa.DateTime(timezone=True)))


def downgrade():
    op.drop_column("word_set_items", "learned_at")
    op.drop_column("word_set_items", "next_review_at")
    op.drop_column("word_set_items", "review_interval_days")
