"""Persist agent reports and tool metadata without changing existing records."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("investigations", sa.Column("agent_metadata", sa.JSON(), nullable=True))
    op.add_column("investigations", sa.Column("report", sa.JSON(), nullable=True))
    op.add_column("investigation_steps", sa.Column("arguments", sa.JSON(), nullable=True))
    op.add_column("investigation_steps", sa.Column("duration_ms", sa.Integer(), nullable=True))


def downgrade():
    op.drop_column("investigation_steps", "duration_ms")
    op.drop_column("investigation_steps", "arguments")
    op.drop_column("investigations", "report")
    op.drop_column("investigations", "agent_metadata")
