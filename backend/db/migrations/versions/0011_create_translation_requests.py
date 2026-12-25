"""Store translation previews independently of saved cards."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "translation_requests",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("result", JSONB()),
        sa.Column("queued_at", sa.DateTime(timezone=True)),
        sa.Column("failed_at", sa.DateTime(timezone=True)),
        sa.Column("word_id", sa.BigInteger(), sa.ForeignKey("words.id", ondelete="SET NULL")),
    )
    op.create_index(
        "ix_translation_requests_unpublished", "translation_requests", ["id"],
        postgresql_where=sa.text("queued_at IS NULL"),
    )
    op.create_index("ix_translation_requests_word_id", "translation_requests", ["word_id"])


def downgrade():
    op.drop_table("translation_requests")
