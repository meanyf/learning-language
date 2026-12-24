"""Cache sentence translations and store the selected word position."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("words", sa.Column("context_words", postgresql.JSONB()))
    op.add_column("words", sa.Column("word_position", sa.Integer()))
    op.create_check_constraint(
        "ck_words_sentence_selection",
        "words",
        """
        (context_words IS NULL AND word_position IS NULL)
        OR (context IS NOT NULL AND context_words IS NOT NULL
            AND word_position IS NOT NULL AND word_position > 0)
        """,
    )
    op.create_table(
        "sentence_translations",
        sa.Column("cache_key", sa.LargeBinary(), primary_key=True),
        sa.Column("sentence", sa.Text(), nullable=False),
        sa.Column("source_language", sa.Text(), nullable=False),
        sa.Column("target_language", sa.Text(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("prompt_version", sa.Integer(), nullable=False),
        sa.Column("context_translation", sa.Text(), nullable=False),
        sa.Column("words", postgresql.JSONB(), nullable=False),
    )


def downgrade():
    op.drop_table("sentence_translations")
    op.drop_constraint("ck_words_sentence_selection", "words", type_="check")
    op.drop_column("words", "word_position")
    op.drop_column("words", "context_words")
