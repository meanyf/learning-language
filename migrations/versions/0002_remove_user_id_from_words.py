"""Remove ownership from the shared words table."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("LOCK TABLE words IN ACCESS EXCLUSIVE MODE")
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM words) THEN
                RAISE EXCEPTION 'Move existing word ownership before removing user_id';
            END IF;
        END;
        $$;
        """
    )
    op.drop_column("words", "user_id")


def downgrade():
    op.add_column("words", sa.Column("user_id", sa.Uuid(), nullable=False))
