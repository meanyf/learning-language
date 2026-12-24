"""Create the shared cache of IPA transcriptions."""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "pronunciations",
        sa.Column("language", sa.Text(), primary_key=True),
        sa.Column("term", sa.Text(), primary_key=True),
        sa.Column("ipa", sa.Text(), nullable=False),
    )


def downgrade():
    op.drop_table("pronunciations")
