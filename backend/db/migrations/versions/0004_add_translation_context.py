"""Store the source context, lemma and context translation."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("words", sa.Column("context", sa.Text()))
    op.add_column("translations", sa.Column("lemma", sa.Text()))
    op.add_column("translations", sa.Column("context_translation", sa.Text()))


def downgrade():
    op.drop_column("translations", "context_translation")
    op.drop_column("translations", "lemma")
    op.drop_column("words", "context")
