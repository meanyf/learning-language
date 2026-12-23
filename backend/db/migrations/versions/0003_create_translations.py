"""Create translations for saved words."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "translations",
        sa.Column("word_id", sa.BigInteger(), sa.ForeignKey("words.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("target_language", sa.Text(), primary_key=True),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("translation", sa.Text()),
        sa.Column("queued_at", sa.DateTime(timezone=True)),
    )
    op.create_index(
        "ix_translations_unpublished",
        "translations",
        ["word_id", "target_language"],
        postgresql_where=sa.text("queued_at IS NULL"),
    )


def downgrade():
    op.drop_table("translations")
