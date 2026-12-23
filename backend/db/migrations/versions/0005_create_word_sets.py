"""Create word sets and their memberships."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "word_sets",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
    )
    op.create_table(
        "word_set_items",
        sa.Column("set_id", sa.BigInteger(), sa.ForeignKey("word_sets.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("word_id", sa.BigInteger(), sa.ForeignKey("words.id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_index("ix_word_set_items_word_id", "word_set_items", ["word_id"])


def downgrade():
    op.drop_table("word_set_items")
    op.drop_table("word_sets")
