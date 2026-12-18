"""Keep a local review separate from the generated report."""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("investigations", sa.Column("review", sa.JSON(), nullable=True))


def downgrade():
    op.drop_column("investigations", "review")
