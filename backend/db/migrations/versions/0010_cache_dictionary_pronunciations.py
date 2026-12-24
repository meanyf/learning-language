"""Reset generated pronunciations and cache dictionary misses."""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DELETE FROM pronunciations")
    op.alter_column("pronunciations", "ipa", existing_type=sa.Text(), nullable=True)


def downgrade():
    op.execute("DELETE FROM pronunciations")
    op.alter_column("pronunciations", "ipa", existing_type=sa.Text(), nullable=False)
