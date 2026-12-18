"""Create investigation and evidence tables."""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("investigations", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("service", sa.String(40), nullable=False), sa.Column("problem", sa.Text(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("investigation_steps", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("investigation_id", sa.String(36), sa.ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tool", sa.String(50), nullable=False), sa.Column("status", sa.String(20), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False))


def downgrade():
    op.drop_table("investigation_steps")
    op.drop_table("investigations")
