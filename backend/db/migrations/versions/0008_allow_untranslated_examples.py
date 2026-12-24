"""Allow storing source quotes without translating the full sentence."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("sentence_translations", "context_translation", nullable=True)
    op.drop_constraint("ck_translations_example_pair", "translations", type_="check")
    op.create_check_constraint(
        "ck_translations_example_translation_requires_example",
        "translations",
        "example_translation IS NULL OR example IS NOT NULL",
    )


def downgrade():
    op.execute(sa.text("DELETE FROM sentence_translations WHERE context_translation IS NULL"))
    op.alter_column("sentence_translations", "context_translation", nullable=False)
    op.execute(sa.text("UPDATE translations SET example = NULL WHERE example_translation IS NULL AND example IS NOT NULL"))
    op.drop_constraint("ck_translations_example_translation_requires_example", "translations", type_="check")
    op.create_check_constraint(
        "ck_translations_example_pair",
        "translations",
        "(example IS NULL) = (example_translation IS NULL)",
    )
