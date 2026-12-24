"""Cache sentence fragments and store selected examples on saved translations."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "sentence_translations",
        sa.Column("fragments", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
    )
    op.add_column("translations", sa.Column("example", sa.Text()))
    op.add_column("translations", sa.Column("example_translation", sa.Text()))
    op.create_check_constraint(
        "ck_translations_example_pair",
        "translations",
        "(example IS NULL) = (example_translation IS NULL)",
    )


def downgrade():
    op.drop_constraint("ck_translations_example_pair", "translations", type_="check")
    op.drop_column("translations", "example_translation")
    op.drop_column("translations", "example")
    op.drop_column("sentence_translations", "fragments")
